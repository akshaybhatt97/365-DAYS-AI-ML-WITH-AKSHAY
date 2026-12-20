import unittest
from trace_experiment import run_experiment
from telemetry import incoming

class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results={r['scenario']:r for r in run_experiment()['results']}
    def test_trace_graph_and_correlation(self):
        for r in self.results.values():
            spans=r['spans']; graph={s['span_id']:s for s in spans}
            self.assertEqual(len(graph),len(spans))
            roots=[s for s in spans if s['parent_span_id'] is None]
            self.assertEqual(len(roots),1)
            for s in spans:
                self.assertEqual(s['trace_id'],r['trace_id'])
                self.assertGreaterEqual(s['duration_ms'],0)
                if s['parent_span_id']: self.assertIn(s['parent_span_id'],graph)
                if s['kind']=='server':
                    parent=graph[s['parent_span_id']]
                    self.assertEqual(parent['kind'],'client')
                    self.assertEqual(parent['service'],s['service'])
            self.assertEqual(sum(s['kind']=='client' for s in spans),8)
            self.assertEqual(sum(s['kind']=='server' for s in spans),8)
    def test_slow_rail(self):
        s=self.results['slow_rail']['summary']
        self.assertEqual(s['slowest_service'],'payment-rail')
        self.assertGreaterEqual(s['slowest_call_ms'],250)
        self.assertEqual(s['decision'],'NO_ISSUE_FLAGGED')
    def test_reference_outage(self):
        r=self.results['rail_outage']
        self.assertEqual(r['summary']['http_errors'],1)
        self.assertEqual(r['decision']['status'],'REVIEW_REQUIRED')
        self.assertTrue(any(s['http_status']==503 and s['service']=='payment-rail' for s in r['spans'] if 'http_status' in s))
    def test_specialist_outage(self):
        r=self.results['risk_outage']
        self.assertEqual(r['summary']['http_errors'],1)
        self.assertEqual(r['decision']['status'],'REVIEW_REQUIRED')
    def test_business_review_is_not_http_error(self):
        r=self.results['mismatch']
        self.assertEqual(r['summary']['http_errors'],0)
        self.assertEqual(r['decision']['status'],'REVIEW_REQUIRED')
    def test_invalid_trace_header(self):
        self.assertIsNone(incoming('not-traceparent'))
        self.assertIsNone(incoming('00-'+'a'*32+'-'+'b'*16+'-01'))
