import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from audit_engine import audit_code
from decision_engine import decide
from citation_validator import validate_citations
from test_citation_validator import EVIDENCE, response, fake_approved

DATE = date(2026, 11, 29)

def finding():
    return {'check_id': 'RC03-004', 'regulatory_rules': [
        {'rule_id': 'EU-1', 'jurisdiction': 'EU', 'temporal_status': 'In force'},
        {'rule_id': 'IN-1', 'jurisdiction': 'India', 'temporal_status': 'Not yet in force',
         'applicable_from': '2027-05-13', 'requirement': 'Security safeguards', 'applicability': 'Applicable fiduciaries'}]}

class DecisionTests(unittest.TestCase):
    def test_no_findings(self):
        d = decide([], DATE)
        self.assertEqual(d['overall']['decision_status'], 'Passed')
        self.assertIn('not a compliance certification', d['overall']['assessment_limitations'][-1])
    def test_offline_finding_and_future(self):
        d = decide([finding()], DATE)
        self.assertEqual(d['overall']['decision_status'], 'Review Required')
        self.assertEqual(d['jurisdictions']['EU']['supporting_rule_ids'], ['EU-1'])
        india = d['jurisdictions']['India']
        self.assertEqual(india['decision_status'], 'Review Required')
        self.assertEqual(india['future_regulatory_obligations'][0]['rule_id'], 'IN-1')
    def test_failed_and_invalid_llm(self):
        f=finding(); f['llm_analysis']={'status':'error'}; f['citation_validation']={'status':'unresolved', 'analyses':[{'status':'valid_citations'}]}
        d=decide([f],DATE)['overall']
        self.assertEqual(d['decision_status'], 'Review Required')
        self.assertIn('LLM_ANALYSIS_UNAVAILABLE',d['reason_codes'])
        self.assertIn('CITATION_VALIDATION_UNRESOLVED',d['reason_codes'])
        f['llm_analysis']={'status':'success'}; f['citation_validation']={}
        self.assertIn('CITATION_VALIDATION_UNRESOLVED',decide([f],DATE)['overall']['reason_codes'])
    def test_model_claims_cannot_decide(self):
        for status in ['Potential conflict','No conflict identified','Recommendation','Insufficient evidence']:
            with self.subTest(status=status):
                f=finding(); f['llm_analysis']={'status':'success','analyses':[{'assessment_status':status}]}
                f['citation_validation']={'status':'valid_citations'}
                d=decide([f],DATE)['overall']
                self.assertEqual(d['decision_status'],'Review Required')
                self.assertIn('LEGAL_REASONING_UNVALIDATED',d['reason_codes'])
    def test_separate_and_priority(self):
        f=finding(); f['regulatory_rules']=f['regulatory_rules'][:1]
        d=decide([f],DATE)
        self.assertEqual(d['jurisdictions']['EU']['decision_status'],'Review Required')
        self.assertEqual(d['jurisdictions']['India']['decision_status'],'Passed')
        d=decide([f, {'check_id':'unknown','regulatory_rules':[]}],DATE)
        self.assertEqual(d['overall']['decision_status'],'Insufficient Information')
        self.assertIn('RULE_MAPPING_MISSING',d['overall']['reason_codes'])
    def test_invalid_rule_metadata_cannot_pass(self):
        cases = [
            (None, 'INVALID_RULE_ENTRY'),
            ('invalid', 'INVALID_RULE_ENTRY'),
            ({'rule_id': 'X', 'jurisdiction': 'Unknown', 'temporal_status': 'In force'}, 'UNKNOWN_RULE_JURISDICTION'),
            ({'rule_id': 'X', 'temporal_status': 'In force'}, 'UNKNOWN_RULE_JURISDICTION'),
            ({'jurisdiction': 'EU', 'temporal_status': 'In force'}, 'RULE_ID_MISSING'),
            ({'rule_id': '  ', 'jurisdiction': 'EU', 'temporal_status': 'In force'}, 'RULE_ID_MISSING'),
        ]
        for rule, code in cases:
            for include_valid in (False, True):
                with self.subTest(rule=rule, include_valid=include_valid):
                    f = finding()
                    f['regulatory_rules'] = ([f['regulatory_rules'][0]] if include_valid else []) + [rule]
                    result = decide([f], DATE)
                    self.assertEqual(result['overall']['decision_status'], 'Insufficient Information')
                    self.assertIn(code, result['overall']['reason_codes'])
                    self.assertIn('RC03-004', result['overall']['supporting_finding_ids'])

    def test_valid_jurisdiction_specific_mapping_is_preserved(self):
        f = finding()
        f['regulatory_rules'] = f['regulatory_rules'][:1]
        result = decide([f], DATE)
        self.assertEqual(result['jurisdictions']['EU']['decision_status'], 'Review Required')
        self.assertEqual(result['jurisdictions']['India']['decision_status'], 'Passed')
        f['regulatory_rules'].append({'jurisdiction': 'India', 'temporal_status': 'In force'})
        result = decide([f], DATE)
        self.assertEqual(result['jurisdictions']['EU']['decision_status'], 'Review Required')
        self.assertEqual(result['jurisdictions']['India']['decision_status'], 'Insufficient Information')
    def test_pipeline_offline(self):
        with patch('llm_analyzer.analyze_finding', side_effect=AssertionError('unexpected')):
            d=audit_code('logger.info("%s", user.email)',DATE)
        self.assertEqual(d['decision']['overall']['decision_status'],'Review Required')
        self.assertNotIn('llm_analysis',d['findings'][0])
    def test_trivial_quotation(self):
        for quote in ['a', '.', 'data']:
            with self.subTest(quote=quote):
                r=response(); r['analyses'][0]['rules'][0]['quotation']=quote
                with patch('citation_validator.approved_for_rule', side_effect=fake_approved):
                    self.assertIn('QUOTATION_TOO_SHORT', {e['code'] for e in validate_citations(r,EVIDENCE)['errors']})

if __name__ == '__main__': unittest.main()
