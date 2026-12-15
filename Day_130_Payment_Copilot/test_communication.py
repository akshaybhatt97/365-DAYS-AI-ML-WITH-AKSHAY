import unittest
from urllib.error import HTTPError
from communication import services, specialist_service, http_json, offline_investigate, Investigation
from payment_tools import CASES, full_evidence, safety_gate

class CommunicationTests(unittest.TestCase):
    def test_nominal(self):
        with services() as endpoints:
            for case in CASES:
                out=offline_investigate(endpoints,case)
                self.assertEqual(out['evidence'],full_evidence(case)); self.assertEqual(out['decision'],safety_gate(full_evidence(case)))
    def test_service_unavailable(self):
        with services(faults={'settlement':'unavailable'}) as endpoints:
            self.assertEqual(offline_investigate(endpoints,'P001')['decision']['status'],'REVIEW_REQUIRED')
    def test_wrong_case(self):
        with services(faults={'settlement':'wrong_case'}) as endpoints:
            out=offline_investigate(endpoints,'P001'); self.assertNotIn('ledger',out['evidence']); self.assertEqual(out['decision']['status'],'REVIEW_REQUIRED')
    def test_incomplete(self):
        with services(faults={'settlement':'incomplete'}) as endpoints:
            self.assertEqual(offline_investigate(endpoints,'P001')['decision']['status'],'REVIEW_REQUIRED')
    def test_replay(self):
        count=[]
        def worker(role,case):
            count.append(case); return {'risk':{'flags':[]}},'demo'
        with specialist_service('risk',worker) as url:
            msg={'task_id':'t1','case_id':'P001','sender':'supervisor','recipient':'risk'}
            self.assertEqual(http_json(url+'/tasks',msg),http_json(url+'/tasks',msg)); self.assertEqual(len(count),1)
            with self.assertRaises(HTTPError) as err: http_json(url+'/tasks',{**msg,'case_id':'P002'})
            self.assertEqual(err.exception.code,409)
    def test_wrong_recipient(self):
        with specialist_service('risk') as url:
            with self.assertRaises(HTTPError) as err: http_json(url+'/tasks',{'task_id':'t1','case_id':'P001','sender':'supervisor','recipient':'dispute'})
            self.assertEqual(err.exception.code,400)
    def test_supervisor_cache(self):
        with services() as endpoints:
            inv=Investigation(endpoints,'P001'); inv.delegate('risk'); inv.delegate('risk'); self.assertEqual(len(inv.trace),3)
if __name__=='__main__': unittest.main()
