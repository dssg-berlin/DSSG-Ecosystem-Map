import sys
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
import app as ui

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

class StreamlitTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(ROOT / 'app.py'), default_timeout=15).run()

    def test_safe_example_and_report_download(self):
        at = self.app()
        at.radio[0].set_value('Safe synthetic example').run()
        self.assertEqual(at.get('code')[0].value, ui.SAFE_EXAMPLE.rstrip('\n'))
        self.assertTrue(at.get('code')[0].proto.show_line_numbers)
        at.button[0].click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state['result']['potential_findings'], 0)
        self.assertIn('No findings were detected', at.session_state['report'])
        self.assertEqual(len(at.get('download_button')), 1)

    def test_pii_example_and_clear(self):
        at = self.app()
        at.radio[0].set_value('Potential PII logging example').run()
        self.assertEqual(at.get('code')[0].value, ui.PII_EXAMPLE.rstrip('\n'))
        self.assertTrue(at.get('code')[0].proto.show_line_numbers)
        at.button[0].click().run()
        self.assertEqual(at.session_state['result']['potential_findings'], 1)
        self.assertEqual(at.session_state['result']['decision']['overall']['decision_status'], 'Review Required')
        at.button[1].click().run()
        with self.assertRaises(KeyError):
            _ = at.session_state['result']
        with self.assertRaises(KeyError):
            _ = at.session_state['assessed_source']

    def test_assessed_source_does_not_change_when_editor_changes(self):
        at = self.app()
        original = 'x = 1\nlogger.info("%s", user.email)\n'
        at.text_area[0].set_value(original).run()
        at.button[0].click().run()
        self.assertEqual(at.session_state['assessed_source'], original)
        self.assertIn('logger.info("%s", user.email)', [x.value for x in at.get('code')])
        self.assertTrue(any('Assessed source · line 2' in x.value for x in at.caption))
        self.assertNotIn(original, at.session_state['report'])
        at.text_area[0].set_value('x = 1\nprint("different")\n').run()
        self.assertEqual(at.session_state['assessed_source'], original)
        self.assertIn('logger.info("%s", user.email)', [x.value for x in at.get('code')])
        self.assertNotIn('print("different")', [x.value for x in at.get('code')])

    def test_complete_irac_redacts_fields(self):
        at = self.app()
        at.radio[0].set_value('Potential PII logging example').run()
        at.radio[1].set_value('AI-assisted assessment').run()
        analysis = {'jurisdiction':'EU', 'issue':'Issue', 'application':'Application', 'conclusion':'Conclusion',
                    'assessment_status':'Clarification required', 'rules':[],
                    'observed_facts':['fact@example.com'], 'counterarguments':['Counterargument'],
                    'missing_information':['Missing item'], 'recommended_actions':['Suggested action']}
        with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'unit-test-dummy'}), patch('llm_analyzer.analyze_finding', return_value={'status':'success', 'analyses':[analysis]}):
            at.button[0].click().run()
        contents = ' '.join(x.value for x in at.markdown)
        for value in ('Observed facts:', '[email redacted]', 'Counterarguments:', 'Counterargument',
                      'Missing information:', 'Missing item', 'Suggested actions:', 'Suggested action'):
            self.assertIn(value, contents)
        self.assertNotIn('fact@example.com', contents)
        self.assertTrue(any('legally unvalidated' in x.value for x in at.caption))

    def test_empty_and_syntax(self):
        at = self.app()
        at.button[0].click().run()
        self.assertTrue(any('Enter Python code' in x.value for x in at.error))
        at.text_area[0].set_value('def invalid(:').run()
        at.button[0].click().run()
        self.assertTrue(any('valid Python syntax' in x.value for x in at.error))

    def test_upload_validation(self):
        def upload(name, data):
            return SimpleNamespace(name=name, size=len(data), getvalue=lambda: data)
        self.assertIn('Unsupported file', ui.read_upload(upload('a.txt', b'x=1'))[1])
        self.assertIn('UTF-8', ui.read_upload(upload('a.py', b'\xff'))[1])
        self.assertIn('100,000', ui.read_upload(upload('a.py', b'x' * 100001))[1])
        self.assertIsNone(ui.read_upload(upload('a.py', b'x=1'))[1])

    def test_streamlit_secrets_can_supply_key(self):
        with patch.dict('os.environ', {'OPENROUTER_API_KEY': ''}), patch.object(ui, 'dotenv_values', return_value={}), patch.object(ui.st, 'secrets', {'OPENROUTER_API_KEY': 'synthetic-key'}):
            self.assertEqual(ui.configured_key(), 'synthetic-key')

    def test_missing_key(self):
        at=self.app()
        at.radio[0].set_value('Potential PII logging example').run()
        at.radio[1].set_value('AI-assisted assessment').run()
        with patch.dict('os.environ', {'OPENROUTER_API_KEY':''}), patch('dotenv.dotenv_values',return_value={}), patch('streamlit.secrets', {}):
            at.button[0].click().run()
        self.assertTrue(any('API key is required' in x.value for x in at.error))

    def test_failed_llm_and_no_rerun_request(self):
        at=self.app()
        at.radio[0].set_value('Potential PII logging example').run()
        at.radio[1].set_value('AI-assisted assessment').run()
        with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'unit-test-dummy'}), patch('llm_analyzer.analyze_finding',return_value={'status':'error','error':'hidden'}) as mock:
            at.button[0].click().run()
            self.assertEqual(mock.call_count,1)
            self.assertEqual(at.session_state['result']['potential_findings'],1)
            self.assertIn('LLM analysis unavailable',at.session_state['report'])
            at.run()
            self.assertEqual(mock.call_count,1)
        self.assertEqual(len(at.exception),0)

if __name__ == '__main__': unittest.main()
