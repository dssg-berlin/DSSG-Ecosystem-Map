# AI Sovereign Safety Net

A preliminary static regulatory assessment for Python code, with optional AI-assisted IRAC analysis. Results do not certify legal compliance. Submit synthetic or non-confidential code only.

## Run locally

Python 3.13 is the locally tested version; select Python 3.13 for Community Cloud. From the project directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

Offline assessment requires no API key or internet connection after dependencies are installed. AI-assisted assessment uses `OPENROUTER_API_KEY` from the environment, the local `.env` file, or Streamlit Secrets. Set the key in `.streamlit/secrets.toml` locally or the Community Cloud app's Secrets settings. Do not commit secrets. The environment takes precedence over `.env`, followed by Streamlit Secrets. Model settings `OPENROUTER_MODEL`, `OPENROUTER_MAX_TOKENS`, and `OPENROUTER_TIMEOUT_SECONDS` use environment variables or `.env`. ERNIE is the default; set `OPENROUTER_MODEL=nvidia/nemotron-3-ultra-550b-a55b:free` to select Nemotron manually. The app never switches models automatically.

## Streamlit Community Cloud

Deploy this repository with `app.py` as the entry point and configure `OPENROUTER_API_KEY` in the app's Secrets settings for optional AI analysis. `requirements.txt` lists the Python runtime dependencies; the `data`, `src`, and `skills` directories must be present in the deployment. The PDF files are needed only for re-extraction, not for the existing extracted corpus. User inputs and results are kept in the Streamlit session and are not intentionally written to server files. Streamlit hosting and the selected model provider have their own data policies.

Dependency versions are bounded but not locked. Test the resolved deployment environment before publishing. PDF re-extraction is optional, requires a separate PyMuPDF installation, and has licensing considerations described in `third_party/README.md`. Generated reports and diagnostic results are local files and are ignored by Git.

## CLI

```bash
.venv/bin/python src/audit_engine.py --report assessment.md
.venv/bin/python src/audit_engine.py tests/sample_app.py --llm --report assessment.md
```

## Repository location and development

This standalone prototype was developed by peterscheinsohn and is maintained separately from LexAudit. From the repository root, first change into `ai-sovereign-safety-net/`; the commands above run from that directory. The transferred source was taken from the original project at commit `f012be7a6c6092e0add9e7a7939ddb59c3f1b5bd`; its two original commits are preserved in the original repository. The upstream IRAC adaptation and MIT notice are in `skills/law-irac/` and `third_party/`.

Run the offline and mocked test suite with:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test*.py' -v
```

`tests/sample_app.py` and the built-in Streamlit examples are synthetic. `examples/synthetic_assessment.md` is an offline sample report. The optional benchmark script makes network requests and is not included in the test command. The historical benchmark report predates the subsequent model configuration and should not be read as a current comparison.

## Architecture and source review

The static analyzer parses Python without executing it. Findings are mapped through a NetworkX knowledge graph; the optional AI mode adds BM25 retrieval, curated source excerpts, IRAC generation and deterministic citation validation. The decision engine reports preliminary outcomes; it does not certify compliance. The Markdown report generator and Streamlit UI use the same audit output.

Regulatory source provenance, the current reuse review and unresolved public-release questions are documented in `third_party/REGULATORY_SOURCES.md`. The IRAC license is preserved in `third_party/ASGARD_IRAC_LICENSE.txt`; no project-wide license has been selected. PDF extraction is optional and its PyMuPDF licensing requires review. An AI request sends structured findings and regulatory excerpts to the configured provider, so deployment and provider data policies should be reviewed before use.
