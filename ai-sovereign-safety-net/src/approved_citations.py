"""Selected, provision-specific excerpts, not complete legal provisions.

Chunk IDs and verbatim text refer to the project's extracted PDF corpus. This
curation identifies the provision, not whether it applies or supports a conclusion.
"""
from pathlib import Path
import json

CORPUS = Path(__file__).resolve().parent.parent / 'data' / 'regulatory_chunks.json'
APPROVED = {
    'EU-GDPR-5-1-c': {'chunk_id': 'GDPR-p35-c2', 'jurisdiction': 'EU', 'source_file': 'regulatory_sources/EU/GDPR.pdf', 'article': '5(1)(c)',
        'excerpt': '(c) adequate, relevant and limited to what is necessary in relation to the purposes for which they are processed (‘data minimisation’);'},
    'EU-GDPR-32-1': {'chunk_id': 'GDPR-p51-c3', 'jurisdiction': 'EU', 'source_file': 'regulatory_sources/EU/GDPR.pdf', 'article': '32(1)',
        'excerpt': 'the controller and the processor shall implement appropriate technical and organisational measures to ensure a level of security appropriate to the risk, including inter alia as appropriate: (a) the pseudonymisation and encryption of personal data;'},
    'IN-DPDP-8-5': {'chunk_id': 'DPDP_Act_2023-p7-c3', 'jurisdiction': 'India', 'source_file': 'regulatory_sources/India/DPDP_Act_2023.pdf', 'article': 'Section 8(5)',
        'excerpt': '(5) A Data Fiduciary shall protect personal data in its possession or under its control, including in respect of any processing undertaken by it or on its behalf by a Data Processor, by taking reasonable security safeguards to prevent personal data breach.'},
    'IN-DPDP-RULE-6': {'chunk_id': 'DPDP_Rules_2025-p26-c1', 'jurisdiction': 'India', 'source_file': 'regulatory_sources/India/DPDP_Rules_2025.pdf', 'article': 'Rule 6',
        'excerpt': 'appropriate data security measures, such as securing of personal data through encryption, obfuscation, masking or the use of virtual tokens mapped to that personal data;'},
}


def approved_for_rule(rule, chunks=None):
    """Return verified selected excerpt or an explicit unavailable status."""
    selected = APPROVED.get(rule.get('rule_id'))
    if selected is None:
        return {'status': 'missing', 'excerpts': []}
    if any(rule.get(k) != selected[k] for k in ('jurisdiction', 'source_file', 'article')):
        return {'status': 'inconsistent_rule_metadata', 'excerpts': []}
    try:
        if chunks is None:
            chunks = json.loads(CORPUS.read_text(encoding='utf-8'))
        matches = [c for c in chunks if isinstance(c, dict) and c.get('chunk_id') == selected['chunk_id']]
        if (len(matches) != 1 or matches[0].get('source_file') != selected['source_file']
                or matches[0].get('jurisdiction') != selected['jurisdiction']
                or not isinstance(matches[0].get('text'), str)
                or selected['excerpt'] not in matches[0]['text']):
            return {'status': 'inconsistent_source', 'excerpts': []}
        return {'status': 'approved', 'excerpts': [{'chunk_id': selected['chunk_id'],
                'text': selected['excerpt'], 'source_file': selected['source_file'],
                'page_number': matches[0].get('page_number')}]}
    except (OSError, ValueError, TypeError):
        return {'status': 'source_unavailable', 'excerpts': []}
