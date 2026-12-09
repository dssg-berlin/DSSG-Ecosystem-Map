import copy
import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from approved_citations import APPROVED, approved_for_rule
from audit_engine import audit_code
from citation_validator import validate_citations
from knowledge_graph import build_graph
from regulatory_evidence import retrieve_regulatory_evidence
from regulatory_retriever import RegulatoryRetriever
from test_citation_validator import analysis

class GroundingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = retrieve_regulatory_evidence(build_graph(), RegulatoryRetriever(), 'RC03-004', date(2026, 11, 29))

    def response(self, evidence=None):
        evidence = evidence or self.evidence
        analyses = []
        for e in evidence:
            rule = e['rule']; excerpt = e['approved_citations']['excerpts'][0]
            a = analysis(rule['jurisdiction'], rule['rule_id'], excerpt['chunk_id'], excerpt['text'], rule['temporal_status'])
            analyses.append(a)
        return {'analyses': analyses}

    def codes(self, response, evidence):
        return {e['code'] for e in validate_citations(response, evidence)['errors']}

    def test_curated_excerpts_match_authoritative_sources(self):
        self.assertEqual(len(APPROVED), 4)
        for entry in self.evidence:
            self.assertEqual(approved_for_rule(entry['rule'])['status'], 'approved')
        self.assertEqual(validate_citations(self.response(), self.evidence)['status'], 'valid_citations')

    def test_article_25_retrieved_for_article_32_is_rejected(self):
        e = next(x for x in self.evidence if x['rule']['rule_id'] == 'EU-GDPR-32-1')
        article25 = next(c for c in e['retrieved_chunks'] if c['chunk_id'] == 'GDPR-p48-c1')
        response = self.response()
        citation = response['analyses'][1]['rules'][0]
        citation.update(chunk_id=article25['chunk_id'], quotation='The controller shall implement appropriate technical and organisational measures')
        self.assertIn(citation['quotation'], article25['text'])
        self.assertIn('CHUNK_NOT_APPROVED_FOR_RULE', self.codes(response, self.evidence))

    def test_missing_or_tampered_approval_is_unresolved(self):
        for change in ('missing', 'changed'):
            evidence = copy.deepcopy(self.evidence)
            if change == 'missing': del evidence[0]['approved_citations']
            else: evidence[0]['approved_citations']['excerpts'][0]['text'] += 'x'
            self.assertIn('APPROVED_EVIDENCE_UNAVAILABLE', self.codes(self.response(), evidence))
            self.assertEqual(validate_citations(self.response(), evidence)['status'], 'unresolved')

    def test_punctuation_change_not_repaired(self):
        response = self.response()
        response['analyses'][0]['rules'][0]['quotation'] = response['analyses'][0]['rules'][0]['quotation'].replace(';', '.')
        self.assertIn('QUOTATION_MISMATCH', self.codes(response, self.evidence))

    def test_evidence_preserved_and_offline_unchanged(self):
        source='logger.info("%s", user.email)'
        offline=audit_code(source, date(2026,11,29))
        self.assertNotIn('regulatory_evidence', offline['findings'][0])
        with patch('llm_analyzer.analyze_finding', return_value={'status':'error'}):
            result=audit_code(source,date(2026,11,29),llm=True)
        f=result['findings'][0]
        self.assertTrue(f['regulatory_evidence'][0]['retrieved_chunks'])
        self.assertEqual(f['regulatory_evidence'][0]['approved_citations']['status'],'approved')
        self.assertEqual(result['decision']['overall']['decision_status'],'Review Required')

if __name__ == '__main__': unittest.main()
