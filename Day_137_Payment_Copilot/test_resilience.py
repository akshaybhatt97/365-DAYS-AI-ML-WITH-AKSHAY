import unittest
from resilience import Breaker, CircuitOpen, replay

class TestResilience(unittest.TestCase):
    def test_recovery(self):
        a,b=replay()['runs']
        self.assertEqual((a['calls'],b['calls'],b['reviews']),(12,5,10))
        self.assertEqual([r['decision'] for r in a['rows']],[r['decision'] for r in b['rows']])
        self.assertTrue(b['rows'][10]['probe'])
        self.assertEqual(b['rows'][10]['state'],'CLOSED')
    def test_failed_probe(self):
        b=replay('outage')['runs'][1]
        self.assertEqual((b['calls'],b['reviews'],b['rows'][-1]['state']),(4,12,'OPEN'))
    def test_mismatch(self):
        b=replay('mismatch')['runs'][1]
        self.assertEqual((b['calls'],b['reviews']),(12,12))
        self.assertTrue(all(r['state']=='CLOSED' for r in b['rows']))
    def test_single_probe(self):
        now=0
        b=Breaker(1,2,lambda:now)
        with self.assertRaises(TimeoutError):
            b.call(lambda: (_ for _ in ()).throw(TimeoutError()))
        now=2
        def probe():
            with self.assertRaises(CircuitOpen):
                b.call(lambda:1)
        b.call(probe)
        self.assertEqual(b.state,'CLOSED')
