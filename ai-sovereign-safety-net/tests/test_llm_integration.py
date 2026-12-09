import json
import os
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import audit_engine
import llm_analyzer

class FakeClient:
    def __init__(self, content=None, finish='stop', error=None):
        self.chat = SimpleNamespace(completions=self)
        self.content, self.finish, self.error = content, finish, error
        self.request = None
    def create(self, **kwargs):
        self.request = kwargs
        if self.error:
            raise self.error
        return SimpleNamespace(choices=[SimpleNamespace(finish_reason=self.finish, message=SimpleNamespace(content=self.content))])

class IntegrationTests(unittest.TestCase):
    def analyze(self, client):
        finding = {'check_id': 'RC03-004', 'pii_fields': ['email', 'person@example.com'], 'raw_code': 'SECRET'}
        return llm_analyzer.analyze_finding(finding, [], date(2026, 11, 29), client)
    def test_success_and_sanitization(self):
        client = FakeClient(json.dumps({'analyses': [{'jurisdiction': 'EU'}]}))
        result = self.analyze(client)
        self.assertEqual(result['status'], 'success')
        self.assertFalse(result['validated'])
        sent = json.dumps(client.request)
        self.assertNotIn('SECRET', sent)
        self.assertNotIn('person@example.com', sent)
        self.assertEqual(client.request['extra_body']['provider']['allow_fallbacks'], False)
    def test_failure_cases(self):
        for client in (FakeClient(''), FakeClient('{'), FakeClient('{}'), FakeClient('{}', 'length'), FakeClient(error=RuntimeError('private'))):
            with self.subTest(client=client):
                result = self.analyze(client)
                self.assertEqual(result['status'], 'error')
                self.assertNotIn('private', str(result))
    def test_default_settings(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(llm_analyzer.request_settings({}), (llm_analyzer.MODEL, 16000, 180.0))
            self.assertEqual(llm_analyzer.request_settings({'OPENROUTER_MODEL': llm_analyzer.NEMOTRON}), (llm_analyzer.NEMOTRON, 5000, 90.0))
    def test_ernie_environment_overrides_dotenv(self):
        client = FakeClient(json.dumps({'analyses': [{'jurisdiction': 'EU'}]}))
        env = {'OPENROUTER_MODEL': 'baidu/ernie-5.5-flash-preview:free',
               'OPENROUTER_MAX_TOKENS': '16000', 'OPENROUTER_TIMEOUT_SECONDS': '180'}
        with patch.dict(os.environ, env, clear=True), patch('llm_analyzer.dotenv_values', return_value={'OPENROUTER_MODEL': llm_analyzer.MODEL}):
            self.assertEqual(self.analyze(client)['status'], 'success')
        self.assertEqual(client.request['model'], env['OPENROUTER_MODEL'])
        self.assertEqual(client.request['max_tokens'], 16000)
        self.assertEqual(client.request['timeout'], 180)
        self.assertEqual(client.request['temperature'], 0)
        self.assertEqual(client.request['extra_body'], {'provider': {'allow_fallbacks': False}})
        self.assertNotIn('models', client.request)
    def test_invalid_settings_fail_before_request(self):
        for env in ({'OPENROUTER_MODEL': 'baidu/ernie-5.5-flash-preview'},
                    {'OPENROUTER_MODEL': 'openrouter/free'},
                    {'OPENROUTER_MAX_TOKENS': '0'}, {'OPENROUTER_TIMEOUT_SECONDS': 'nan'},
                    {'OPENROUTER_TIMEOUT_SECONDS': '-1'}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True), patch('llm_analyzer.dotenv_values', return_value={}):
                client = FakeClient('{}')
                self.assertEqual(self.analyze(client)['status'], 'error')
                self.assertIsNone(client.request)
    def test_offline_compatibility(self):
        with patch('llm_analyzer.analyze_finding', side_effect=AssertionError('unexpected')):
            result = audit_engine.audit_code('logger.info("%s", user.email)', date(2026, 11, 29))
        self.assertEqual(result['potential_findings'], 1)
        self.assertNotIn('llm_analysis', result['findings'][0])
        self.assertTrue(result['findings'][0]['regulatory_rules'])
    def test_pipeline_integration(self):
        with patch('llm_analyzer.analyze_finding', return_value={'status': 'success', 'validated': False}) as call:
            result = audit_engine.audit_code('logger.info("%s", user.email)', date(2026, 11, 29), llm=True)
        self.assertFalse(result['findings'][0]['llm_analysis']['validated'])
        self.assertTrue(call.call_args.args[1])
        self.assertEqual(call.call_args.args[2], date(2026, 11, 29))

if __name__ == '__main__':
    unittest.main()
