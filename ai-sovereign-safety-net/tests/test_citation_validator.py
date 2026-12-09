import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from citation_validator import validate_citations
from audit_engine import audit_code

EVIDENCE = [
    {'rule': {'rule_id': 'EU-1', 'jurisdiction': 'EU', 'temporal_status': 'In force'}, 'retrieved_chunks': [{'chunk_id': 'C1', 'text': 'Personal data must be protected with suitable safeguards.'}]},
    {'rule': {'rule_id': 'IN-1', 'jurisdiction': 'India', 'temporal_status': 'Not yet in force'}, 'retrieved_chunks': [{'chunk_id': 'C2', 'text': 'Reasonable safeguards must protect personal data.'}]},
]
for entry in EVIDENCE:
    c = entry['retrieved_chunks'][0]
    entry['approved_citations'] = {'status': 'approved', 'excerpts': [{'chunk_id': c['chunk_id'], 'text': c['text']}]}

def fake_approved(rule):
    for entry in EVIDENCE:
        if entry['rule']['rule_id'] == rule.get('rule_id'):
            return entry['approved_citations']
    return {'status': 'missing', 'excerpts': []}
def analysis(jurisdiction, rid, cid, quote, status):
    return {'jurisdiction': jurisdiction, 'issue': 'Whether safeguards apply?', 'observed_facts': ['A fact'],
            'rules': [{'rule_id': rid, 'chunk_id': cid, 'quotation': quote, 'requirement': 'Safeguards', 'temporal_status': status}],
            'application': 'Application', 'counterarguments': [], 'missing_information': [], 'conclusion': 'Preliminary',
            'assessment_status': 'Clarification required', 'recommended_actions': []}

def response():
    return {'analyses': [analysis('EU','EU-1','C1','data must be protected','In force'),
                         analysis('India','IN-1','C2','Reasonable safeguards','Not yet in force')]}

class CitationTests(unittest.TestCase):
    def setUp(self):
        mock = patch('citation_validator.approved_for_rule', side_effect=fake_approved)
        mock.start()
        self.addCleanup(mock.stop)
    def codes(self, obj, evidence=EVIDENCE):
        return {x['code'] for x in validate_citations(obj, evidence)['errors']}
    def test_valid(self):
        r = validate_citations(response(), EVIDENCE)
        self.assertEqual(r['status'], 'valid_citations')
        self.assertFalse(r['legal_reasoning_validated'])
    def test_unknown_ids_and_other_rule_chunk(self):
        for field, value, code in [('rule_id','fake','UNKNOWN_RULE_ID'), ('chunk_id','fake','CHUNK_NOT_APPROVED_FOR_RULE'), ('chunk_id','C2','CHUNK_NOT_APPROVED_FOR_RULE')]:
            with self.subTest(value=value):
                r=response(); r['analyses'][0]['rules'][0][field]=value
                self.assertIn(code,self.codes(r))
    def test_changed_or_combined_quotes(self):
        for quote in ['data must be PROTECTED', 'Personal data...safeguards.', '']:
            with self.subTest(quote=quote):
                r=response(); r['analyses'][0]['rules'][0]['quotation']=quote
                self.assertIn('QUOTATION_MISMATCH',self.codes(r))
    def test_temporal_and_jurisdiction(self):
        r=response(); r['analyses'][1]['rules'][0]['temporal_status']='In force'
        self.assertIn('TEMPORAL_STATUS_MISMATCH',self.codes(r))
        r=response(); r['analyses'][1]['jurisdiction']='EU'
        self.assertIn('JURISDICTION_MISMATCH',self.codes(r))
        self.assertIn('MISSING_JURISDICTION',self.codes(r))
    def test_missing_coverage_and_evidence(self):
        r=response(); r['analyses'].pop()
        self.assertTrue({'MISSING_JURISDICTION','MISSING_RULE_COVERAGE'} <= self.codes(r))
        r=response(); r['analyses'][0]['rules']=[]
        self.assertTrue({'EMPTY_CITATIONS','MISSING_RULE_COVERAGE'} <= self.codes(r))
        e=copy.deepcopy(EVIDENCE); e[0]['retrieved_chunks']=[]
        self.assertIn('NO_RETRIEVED_CHUNKS',self.codes(response(),e))
    def test_malformed(self):
        for obj in [None, '', {}, {'analyses': []}, {'analyses':[None]}, {'analyses':[{'assessment_status': []}]}]:
            with self.subTest(obj=obj): self.assertEqual(validate_citations(obj,EVIDENCE)['status'],'unresolved')
        r=response(); r['analyses'][0]['assessment_status']='Compliant'
        self.assertIn('INVALID_ASSESSMENT_STATUS',self.codes(r))
    def test_integration_and_offline(self):
        source='logger.info("%s", user.email)'
        offline=audit_code(source,date(2026,11,29))
        self.assertNotIn('citation_validation',offline['findings'][0])
        with patch('llm_analyzer.analyze_finding',return_value={'status':'error','raw_response':'bad'}):
            result=audit_code(source,date(2026,11,29),llm=True)
        finding=result['findings'][0]
        self.assertEqual(finding['llm_analysis']['raw_response'],'bad')
        self.assertEqual(finding['citation_validation']['status'],'unresolved')

if __name__ == '__main__': unittest.main()
