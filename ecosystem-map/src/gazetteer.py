"""Offline city lookup for Germany and India using GeoNames data (via the geonamescache package).

Matching is deliberately conservative: a city is only pinned when one place clearly wins.
"""
import ast
import re
import unicodedata

import geonamescache

COUNTRY_CODES = {"Germany": "DE", "India": "IN"}

# Tokens that are country names, not cities ("Code for Germany" -> city "Germany").
COUNTRY_WORDS = {"germany", "deutschland", "india", "bharat", "republic of india", "federal republic of germany"}

# A place is chosen among several with the same name only if it is at least this many times
# more populous than the next one (e.g. Frankfurt am Main vs Frankfurt (Oder)).
DOMINANCE = 5

# Alternate names this short are skipped: GeoNames lists codes and abbreviations as alternates.
MIN_ALT_LEN = 4

_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"})


def norm_key(s):
    """Lower-case, ß -> ss, accents removed, punctuation removed, spaces collapsed."""
    s = s.casefold().replace("ß", "ss")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def keys_for(s):
    """Keys to try for one name: plain (München -> munchen) and German transliteration (-> muenchen)."""
    s = s.strip()
    if not s:
        return []
    plain = norm_key(s)
    translit = norm_key(s.casefold().translate(_UMLAUTS))
    return [k for k in dict.fromkeys([plain, translit]) if k]


class Gazetteer:
    def __init__(self, countries=("DE", "IN"), min_city_population=500, overrides=None):
        """overrides: {(country name, city name): geonameid or None}. None means "never pin this name"."""
        cities = geonamescache.GeonamesCache(min_city_population=min_city_population).get_cities()
        self.overrides = {}
        for (country, name), gid in (overrides or {}).items():
            cc = COUNTRY_CODES.get(country)
            for k in keys_for(name):
                self.overrides[(cc, k)] = gid
        self.places = {}
        self.index = {}  # (country code, key) -> set of geonameids
        for c in cities.values():
            cc = c["countrycode"]
            if cc not in countries:
                continue
            gid = int(c["geonameid"])
            self.places[gid] = {
                "geonameid": gid, "name": c["name"], "country_code": cc, "admin1code": c.get("admin1code"),
                "lat": float(c["latitude"]), "lon": float(c["longitude"]), "population": int(c.get("population") or 0),
            }
            names = [c["name"]] + [a for a in (c.get("alternatenames") or []) if len(a) >= MIN_ALT_LEN]
            for n in names:
                for k in keys_for(n):
                    self.index.setdefault((cc, k), set()).add(gid)

    # ------------------------------------------------------------------ parsing
    @staticmethod
    def candidates(city_raw):
        """Split a raw city value into ordered name candidates.

        Handles plain strings ("Berlin"), list text produced by str(list) ("['Berlin']"),
        and several values in one field ("Berlin, Germany", "Berlin / Hamburg").
        """
        if city_raw is None:
            return []
        s = str(city_raw).strip()
        if not s or s.lower() in {"nan", "none", "null"}:
            return []
        parts = []
        if s.startswith("[") and s.endswith("]"):
            try:
                v = ast.literal_eval(s)
                if isinstance(v, (list, tuple)):
                    parts = [str(x) for x in v]
            except (ValueError, SyntaxError):
                parts = [s.strip("[]")]
        else:
            parts = [s]
        out = []
        for p in parts:
            for t in re.split(r"[;,|/]", p):
                t = t.strip().strip("'\"").strip()
                if t and norm_key(t) not in COUNTRY_WORDS:
                    out.append(t)
        return list(dict.fromkeys(out))

    # ------------------------------------------------------------------ lookup
    def _match_name(self, name, cc):
        variants = [name]
        no_paren = re.sub(r"\s*\(.*?\)\s*", " ", name).strip()
        if no_paren and no_paren != name:
            variants.append(no_paren)
        if "-" in name:
            variants.append(name.split("-")[0].strip())
        for v in variants:
            ids = set()
            for k in keys_for(v):
                ids |= self.index.get((cc, k), set())
            if ids:
                return ids
        return set()

    def lookup(self, city_raw, country):
        """Return a dict describing the match for one raw city value in one country (by name)."""
        cc = COUNTRY_CODES.get(country)
        result = {"geocode_status": None, "geonameid": None, "geo_place": None, "lat": None, "lon": None,
                  "city_token": None, "n_candidates": 0, "candidate_places": None}
        cands = self.candidates(city_raw)
        if cc is None or not cands:
            result["geocode_status"] = "no_city"
            return result
        for token in cands:
            ov = next((self.overrides[(cc, k)] for k in keys_for(token) if (cc, k) in self.overrides), "unset")
            if ov != "unset":
                result["city_token"] = token
                if ov is None:
                    result["geocode_status"] = "override_skip"
                    return result
                p = self.places.get(int(ov))
                if p is None:
                    raise ValueError(f"override for {token!r} points to geonameid {ov}, which is not a {cc} place")
                result.update(geocode_status="override", geonameid=p["geonameid"], geo_place=p["name"],
                              lat=p["lat"], lon=p["lon"], n_candidates=1)
                return result
            ids = self._match_name(token, cc)
            if not ids:
                continue
            ranked = sorted((self.places[i] for i in ids), key=lambda p: -p["population"])
            result.update(city_token=token, n_candidates=len(ranked),
                          candidate_places="; ".join(f"{p['name']} ({p['population']})" for p in ranked[:5]))
            top = ranked[0]
            if len(ranked) == 1:
                status = "matched"
            elif top["population"] > 0 and top["population"] >= DOMINANCE * ranked[1]["population"]:
                status = "ambiguous_resolved"
            else:
                result["geocode_status"] = "ambiguous"
                return result
            result.update(geocode_status=status, geonameid=top["geonameid"], geo_place=top["name"],
                          lat=top["lat"], lon=top["lon"])
            return result
        result["geocode_status"] = "not_found"
        return result

    def place(self, geonameid):
        return self.places.get(int(geonameid))
