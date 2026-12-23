import unittest
from unittest.mock import patch
from routing import *
class RoutingTests(unittest.TestCase):
    def test_disjoint(self):
        self.assertFalse({q.lower() for qs in TRAIN.values() for q in qs}&{q.lower() for qs in TEST.values() for q in qs})
    def test_no_tool(self):
        with patch('routing.read_evidence') as tool:
            self.assertIsNone(route('Change password',.3)['tool'])
            tool.assert_not_called()
    def test_known(self):
        self.assertEqual(route('Show fraud alerts',.3)['evidence'],read_evidence('P003','risk'))
    def test_count(self):
        for t in (0,.3,.5,.7):
            r=evaluate(t)
            self.assertEqual(r['correct']+r['wrong']+r['abstained'],32)
    def test_limit(self):
        self.assertIsNotNone(route('Why did the refund fail',.3)['tool'])
