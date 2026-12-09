"""Deterministic citation and structure checks; does not assess legal reasoning."""

import re
from approved_citations import approved_for_rule

STATUSES = {'Potential conflict', 'Clarification required', 'Recommendation',
            'No conflict identified', 'Insufficient evidence'}
ANALYSIS_FIELDS = {'jurisdiction': str, 'issue': str, 'observed_facts': list,
                   'rules': list, 'application': str, 'counterarguments': list,
                   'missing_information': list, 'conclusion': str,
                   'assessment_status': str, 'recommended_actions': list}
CITATION_FIELDS = {'rule_id': str, 'chunk_id': str, 'quotation': str,
                   'requirement': str, 'temporal_status': str}


def validate_citations(response, evidence):
    """Validate parsed model output against the exact per-rule retrieved evidence."""
    errors = []
    def add(code, location, message):
        errors.append({'code': code, 'location': location, 'message': message})

    rules = {}
    if not isinstance(evidence, list) or not evidence:
        add('MISSING_EVIDENCE', 'evidence', 'No regulatory evidence was supplied.')
        evidence = []
    for i, entry in enumerate(evidence):
        if not isinstance(entry, dict) or not isinstance(entry.get('rule'), dict):
            add('INVALID_EVIDENCE', f'evidence[{i}]', 'Evidence must contain rule metadata.')
            continue
        rule = entry['rule']
        rid, jurisdiction, temporal = rule.get('rule_id'), rule.get('jurisdiction'), rule.get('temporal_status')
        if not all(isinstance(x, str) and x for x in (rid, jurisdiction, temporal)):
            add('INVALID_EVIDENCE', f'evidence[{i}]', 'Rule ID, jurisdiction and temporal status are required.')
            continue
        chunks = entry.get('retrieved_chunks')
        if not isinstance(chunks, list):
            add('INVALID_EVIDENCE', f'evidence[{i}]', 'Retrieved chunks must be a list.')
            chunks = []
        chunk_map = {}
        for c in chunks:
            if isinstance(c, dict) and isinstance(c.get('chunk_id'), str) and isinstance(c.get('text'), str):
                chunk_map[c['chunk_id']] = c['text']
            else:
                add('INVALID_EVIDENCE', f'evidence[{i}]', 'A retrieved chunk lacks an ID or text.')
        if not chunk_map:
            add('NO_RETRIEVED_CHUNKS', f'evidence[{i}]', f'No source chunks available for rule {rid}.')
        if rid in rules:
            add('INVALID_EVIDENCE', f'evidence[{i}]', f'Duplicate rule metadata for {rid}.')
        approved = approved_for_rule(rule)
        supplied = entry.get('approved_citations')
        if approved['status'] != 'approved' or supplied != approved:
            add('APPROVED_EVIDENCE_UNAVAILABLE', f'evidence[{i}].approved_citations',
                f'Approved evidence for {rid} is missing or inconsistent with the curated source.')
            approved_chunks = {}
        else:
            approved_chunks = {x['chunk_id']: x['text'] for x in approved['excerpts']}
        rules[rid] = {'jurisdiction': jurisdiction, 'temporal_status': temporal, 'chunks': chunk_map,
                      'approved_chunks': approved_chunks}

    if not isinstance(response, dict):
        add('INVALID_RESPONSE', 'response', 'Response must be a JSON object.')
        analyses = []
    elif not isinstance(response.get('analyses'), list):
        add('INVALID_ANALYSES', 'analyses', 'Analyses must be an array.')
        analyses = []
    else:
        analyses = response['analyses']
    if not analyses:
        add('EMPTY_ANALYSES', 'analyses', 'At least one analysis is required.')
    seen_jurisdictions, covered_rules = set(), set()
    analysis_results = []
    for i, analysis in enumerate(analyses):
        loc = f'analyses[{i}]'
        start = len(errors)
        if not isinstance(analysis, dict):
            add('INVALID_ANALYSIS', loc, 'Analysis must be an object.')
            analysis_results.append({'index': i, 'status': 'unresolved'})
            continue
        for key, typ in ANALYSIS_FIELDS.items():
            value = analysis.get(key)
            if not isinstance(value, typ):
                add('INVALID_FIELD', f'{loc}.{key}', f'{key} must be a {typ.__name__}.')
            elif typ is str and not value.strip():
                add('EMPTY_FIELD', f'{loc}.{key}', f'{key} must not be empty.')
            elif typ is list and key != 'rules' and any(not isinstance(x, str) for x in value):
                add('INVALID_FIELD', f'{loc}.{key}', f'{key} must contain only strings.')
        jurisdiction = analysis.get('jurisdiction')
        known_jurisdictions = {r['jurisdiction'] for r in rules.values()}
        if isinstance(jurisdiction, str):
            if jurisdiction not in known_jurisdictions:
                add('UNKNOWN_JURISDICTION', f'{loc}.jurisdiction', 'Jurisdiction is not present in the supplied rule metadata.')
            else:
                seen_jurisdictions.add(jurisdiction)
        status = analysis.get('assessment_status')
        if not isinstance(status, str) or status not in STATUSES:
            add('INVALID_ASSESSMENT_STATUS', f'{loc}.assessment_status', 'Assessment status is not an allowed value.')
        citations = analysis.get('rules')
        if not isinstance(citations, list):
            citations = []
        if not citations:
            add('EMPTY_CITATIONS', f'{loc}.rules', 'Analysis has no citations; its claims remain unsupported.')
        for j, citation in enumerate(citations):
            cloc = f'{loc}.rules[{j}]'
            before = len(errors)
            if not isinstance(citation, dict):
                add('INVALID_CITATION', cloc, 'Citation must be an object.')
                continue
            for key, typ in CITATION_FIELDS.items():
                value = citation.get(key)
                if not isinstance(value, typ) or not value.strip():
                    add('INVALID_CITATION_FIELD', f'{cloc}.{key}', f'{key} must be a non-empty string.')
            rid, cid, quote = citation.get('rule_id'), citation.get('chunk_id'), citation.get('quotation')
            rule = rules.get(rid) if isinstance(rid, str) else None
            if rule is None:
                add('UNKNOWN_RULE_ID', f'{cloc}.rule_id', 'Rule ID is not in evidence for this finding.')
                continue
            if jurisdiction != rule['jurisdiction']:
                add('JURISDICTION_MISMATCH', f'{cloc}.rule_id', 'Analysis jurisdiction differs from rule metadata.')
            if citation.get('temporal_status') != rule['temporal_status']:
                add('TEMPORAL_STATUS_MISMATCH', f'{cloc}.temporal_status', 'Temporal status differs from supplied rule metadata.')
            if not isinstance(cid, str) or cid not in rule['approved_chunks']:
                add('CHUNK_NOT_APPROVED_FOR_RULE', f'{cloc}.chunk_id', 'Chunk is not an approved citation source for this rule; retrieval alone is insufficient.')
            elif not isinstance(quote, str) or not quote.strip() or quote not in rule['approved_chunks'][cid]:
                add('QUOTATION_MISMATCH', f'{cloc}.quotation', 'Quotation must be a non-empty exact contiguous substring of the approved excerpt.')
            elif sum(ch.isalnum() for ch in quote) < 12 or len(re.findall(r'[^\W_]+', quote, re.UNICODE)) < 2:
                # A mechanical floor, not a test of meaning or legal support.
                add('QUOTATION_TOO_SHORT', f'{cloc}.quotation', 'Quotation must contain at least 12 letters or digits in at least two words; this heuristic does not assess legal meaning.')
            if len(errors) == before:
                covered_rules.add(rid)
        analysis_results.append({'index': i, 'status': 'valid_citations' if len(errors) == start else 'unresolved'})
    for jurisdiction in sorted({r['jurisdiction'] for r in rules.values()} - seen_jurisdictions):
        add('MISSING_JURISDICTION', 'analyses', f'No analysis for jurisdiction {jurisdiction}.')
    for rid in sorted(set(rules) - covered_rules):
        add('MISSING_RULE_COVERAGE', 'analyses', f'No valid citation covers rule {rid}.')
    missing_jurisdictions = {rules[rid]['jurisdiction'] for rid in set(rules) - covered_rules}
    for item in analysis_results:
        analysis = analyses[item['index']]
        if (isinstance(analysis, dict) and isinstance(analysis.get('jurisdiction'), str)
                and analysis['jurisdiction'] in missing_jurisdictions):
            item['status'] = 'unresolved'
    # Coverage gaps affect the overall result even when individual citations are sound.
    return {'status': 'unresolved' if errors else 'valid_citations', 'errors': errors,
            'analyses': analysis_results, 'legal_reasoning_validated': False,
            'scope': 'Citation and structure checks only; legal interpretation requires independent review.'}
