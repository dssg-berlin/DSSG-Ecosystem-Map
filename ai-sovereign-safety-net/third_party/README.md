# Third-party materials

`skills/law-irac/SKILL.md` and the adapted `skills/law-irac/REGULATORY_IRAC.md` derive from the Asgard AI Platform skills project. The original repository's MIT license and copyright notice are included in `ASGARD_IRAC_LICENSE.txt`. Source: https://github.com/asgard-ai-platform/skills . Verify the original skill provenance and attribution for the version used before publication.

`src/pdf_extractor.py` optionally imports PyMuPDF, which is available under AGPL-3.0 or a commercial license. It is not installed through `requirements.txt` and is not used by the Streamlit app or existing corpus retrieval. Review the applicable licensing obligations before distributing or using the extractor; install it separately only if needed.

The runtime dependencies and their declared licenses as observed in the local environment are Streamlit (Apache-2.0), NetworkX (BSD-3-Clause), rank-bm25 (Apache-2.0), NumPy (BSD-3-Clause with bundled components under other licenses), OpenAI Python SDK (Apache-2.0), httpx2 (BSD-3-Clause), certifi (MPL-2.0), and python-dotenv (BSD-3-Clause). Review the resolved versions and transitive dependencies for the target deployment.

EU regulatory material is from EUR-Lex and Indian documents from official publications. Confirm source and redistribution rights for each PDF, extracted page and text chunk before publishing them. The EUR-Lex legal notice permits reuse of legal documents subject to stated exceptions: https://eur-lex.europa.eu/content/legal-notice/legal-notice.html . No blanket permission for the Indian sources has been established by this review.

No project license is selected by this file.

See [REGULATORY_SOURCES.md](REGULATORY_SOURCES.md) for instrument-level sources, the Indian statutory reuse provisions and outstanding review.
