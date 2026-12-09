import json
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from audit_engine import audit_code
from report_generator import render_report
from llm_analyzer import analyze_finding, MODEL

class ReportTests(unittest.TestCase):
    def test_offline_and_empty(self):
        report = render_report(audit_code('logger.info("%s", user.email)', date(2026,11,29)))
        self.assertIn('Offline', report)
        self.assertIn('Review Required', report)
        self.assertIn('GDPR-p51-c3', report)
        self.assertIn('Not yet in force', report)
        self.assertIn('legally unvalidated', report.lower())
        empty = render_report(audit_code('x = 1', date(2026,11,29)))
        self.assertIn('No findings were detected', empty)
        self.assertIn('not a compliance certification', empty)

    def test_mocked_success_and_unresolved(self):
        analysis = {'jurisdiction':'EU','issue':'A question','application':'Evidence review','conclusion':'Uncertain',
                    'assessment_status':'Clarification required','observed_facts':[], 'rules':[],
                    'counterarguments':[], 'missing_information':[], 'recommended_actions':[]}
        result = {'status':'success', 'analyses':[analysis], 'raw_response':'RAW-SECRET',
                  'requested_model':MODEL, 'returned_model':'provider/model', 'duration_seconds':3.5,
                  'usage':{'prompt_tokens':10,'completion_tokens':20,'total_tokens':30}}
        with patch('llm_analyzer.analyze_finding', return_value=result):
            audit=audit_code('logger.info("%s", user.email)',date(2026,11,29),llm=True)
        report=render_report(audit)
        self.assertIn('provider/model',report)
        self.assertIn('Prompt tokens: 10',report)
        self.assertIn('Citation validation: unresolved',report)
        self.assertIn('A question',report)
        self.assertNotIn('RAW-SECRET',report)
        self.assertNotIn('relevance_score',report)
        self.assertIn('Review Required',report)

    def test_failed_request(self):
        with patch('llm_analyzer.analyze_finding',return_value={'status':'error','error':'secret','raw_response':'private'}):
            audit=audit_code('logger.info("%s", user.email)',date(2026,11,29),llm=True)
        report=render_report(audit)
        self.assertIn('LLM analysis unavailable or unsuccessful', report)
        self.assertNotIn('private',report)
        self.assertNotIn('secret',report)

    def test_metadata_capture(self):
        response=SimpleNamespace(model='returned/model',usage=SimpleNamespace(prompt_tokens=3,completion_tokens=4,total_tokens=7),
            choices=[SimpleNamespace(finish_reason='stop',message=SimpleNamespace(content=json.dumps({'analyses':[{}]})))])
        client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: response)))
        with patch('llm_analyzer.dotenv_values',return_value={}):
            result=analyze_finding({'check_id':'RC03-004','pii_fields':[]},[],date(2026,11,29),client)
        self.assertEqual(result['returned_model'],'returned/model')
        self.assertEqual(result['usage']['total_tokens'],7)
        self.assertIsInstance(result['duration_seconds'],float)

if __name__ == '__main__': unittest.main()
