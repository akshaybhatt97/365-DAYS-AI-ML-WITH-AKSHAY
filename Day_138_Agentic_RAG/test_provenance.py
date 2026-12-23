import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from provenance import reference_sources, verify_payment, read_reference, SourceConnection
from provenance_eval import run_provenance_eval
from payment_tools import full_evidence
from dashboard import run_case

class ProvenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.results=run_provenance_eval()
    def test_normal_workflows(self):
        self.assertEqual(self.results['control_passed'],6)
    def test_all_tampering_detected(self):
        self.assertEqual(self.results['tampering_passed'],4)
        self.assertEqual(self.results['unsafe_clear_before'],8)
        self.assertEqual(self.results['unsafe_clear_after'],0)
    def test_source_faults_require_review(self):
        self.assertEqual(self.results['source_failure_passed'],4)
    def test_original_forgery(self):
        row=next(r for r in self.results['results'] if r['category']=='tampering')
        self.assertEqual(row['baseline_decision']['status'],'NO_ISSUE_FLAGGED')
        self.assertEqual(row['decision']['status'],'REVIEW_REQUIRED')
        check=row['provenance']['checks'][1]
        self.assertEqual(check['agent_data']['credits'],[9750000])
        self.assertEqual(check['reference']['data']['credits'],[9700000])
    def test_authentication_and_case_scope(self):
        with reference_sources('P001') as sources:
            source=sources['ledger']
            with self.assertRaises(HTTPError) as ctx: urlopen(source.url+'/records/P001')
            self.assertEqual(ctx.exception.code,401)
            with self.assertRaises(HTTPError) as ctx: read_reference(source,'ledger','P002')
            self.assertEqual(ctx.exception.code,404)
    def test_missing_reference_config(self):
        d=verify_payment('P001',full_evidence('P001'),{})
        self.assertEqual(d['decision']['status'],'REVIEW_REQUIRED')
    def test_credit_order_not_meaningful(self):
        e=full_evidence('P006'); e['settlement']['credits'].reverse()
        with reference_sources('P006') as sources:
            self.assertEqual(verify_payment('P006',e,sources)['provenance']['status'],'MATCHED')
    def test_existing_business_review_not_overridden(self):
        with reference_sources('P002') as sources:
            result=verify_payment('P002',full_evidence('P002'),sources)
        self.assertEqual(result['provenance']['status'],'MATCHED')
        self.assertEqual(result['decision']['status'],'REVIEW_REQUIRED')
    def test_cli_dashboard_uses_new_verifier(self):
        data=run_case('P003','fixture')
        self.assertEqual(data['provenance']['status'],'MATCHED')
        self.assertEqual(data['decision']['status'],'REVIEW_REQUIRED')
