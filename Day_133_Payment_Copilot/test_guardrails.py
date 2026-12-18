import unittest
from urllib.error import HTTPError
from guardrails import ToolPolicy, PolicyDenied, run_lab, valid_evidence
from communication import services, http_json, offline_investigate
from payment_tools import read_evidence, full_evidence, safety_gate
from dashboard import run_case

class GuardrailTests(unittest.TestCase):
    def test_lab(self):
        lab=run_lab()
        self.assertEqual((lab['passed'],lab['total'],lab['blocked'],lab['allowed']),(10,10,7,3))
        for row in lab['results']:
            if row['status']=='BLOCKED' and row['scenario']!='Malformed evidence response':
                self.assertEqual(row['backend_reads'],0)
    def test_budget(self):
        audit=[]; p=ToolPolicy('risk','P003',read_evidence,limit=1,audit=audit.append)
        p.execute('risk','P003',{})
        with self.assertRaises(PolicyDenied): p.execute('risk','P003',{})
        self.assertTrue(p.violated)
        self.assertEqual([e['status'] for e in audit],['ALLOWED','BLOCKED'])
    def test_backend_failure(self):
        def broken(*a): raise RuntimeError('backend error')
        audit=[]; p=ToolPolicy('risk','P003',broken,audit=audit.append)
        with self.assertRaises(PolicyDenied): p.execute('risk','P003',{})
        self.assertEqual(audit[-1]['status'],'BLOCKED')
    def test_strict_schema(self):
        for data in [{'flags':'none'},{'flags':[False]},{'flags':[],'extra':'x'}]:
            self.assertFalse(valid_evidence('risk',data))
        self.assertFalse(valid_evidence('ledger',{'gross':True,'refund':0,'currency':'INR'}))
    def test_case_scope_http(self):
        with services(case_scope='P003') as urls:
            with self.assertRaises(HTTPError) as ctx:
                http_json(urls['risk']+'/tasks',dict(task_id='test',case_id='P001',sender='supervisor',recipient='risk'))
            self.assertEqual(ctx.exception.code,403)
    def test_invalid_worker_output(self):
        def bad(role,case):
            from communication import fixture_worker
            if role=='risk': return {'risk':{'flags':'none'}}, 'bad'
            return fixture_worker(role,case)
        with services(bad,case_scope='P001') as urls:
            result=offline_investigate(urls,'P001')
        self.assertNotIn('risk',result['evidence'])
        self.assertEqual(result['decision']['status'],'REVIEW_REQUIRED')
    def test_invalid_evidence_fails_closed(self):
        e=full_evidence('P001'); e['settlement']['credits']='9750000'
        self.assertEqual(safety_gate(e)['status'],'REVIEW_REQUIRED')
    def test_dashboard_fixture_audit(self):
        result=run_case('P003','fixture')
        self.assertEqual(len(result['guardrail_events']),4)
        self.assertTrue(all(x['status']=='ALLOWED' for x in result['guardrail_events']))
        self.assertEqual(result['decision']['reasons'],['Amount mismatch'])
