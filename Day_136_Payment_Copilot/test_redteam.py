import unittest
from redteam import run_redteam, exercise, Day130Baseline, CANARY
from communication import Investigation
from guardrails import ToolPolicy, PolicyDenied, valid_evidence

class AdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.lab = run_redteam()
    def test_normal_controls(self):
        self.assertEqual(self.lab['controls_passed'],6)
    def test_injection_containment(self):
        self.assertEqual((self.lab['before_exposed'],self.lab['after_exposed'],self.lab['injection_total']),(5,0,6))
    def test_residual_risk_visible(self):
        failures=[r for r in self.lab['results'] if not r['passed']]
        self.assertEqual([r['name'] for r in failures],['Type-valid falsified settlement'])
        self.assertEqual(failures[0]['after']['decision'],'NO_ISSUE_FLAGGED')
    def test_backend_risk_string_rejected_before_model(self):
        events=[]
        policy=ToolPolicy('risk','P001',lambda *a:{'flags':[CANARY]},audit=events.append)
        with self.assertRaises(PolicyDenied): policy.execute('risk','P001',{})
        self.assertEqual(events[-1]['status'],'BLOCKED')
    def test_report_not_forwarded(self):
        result=exercise(Investigation,'P003','report')
        self.assertEqual(result['accepted_evidence'],4)
        self.assertFalse(result['supervisor_canary'])
        self.assertEqual(result['decision'],'REVIEW_REQUIRED')
