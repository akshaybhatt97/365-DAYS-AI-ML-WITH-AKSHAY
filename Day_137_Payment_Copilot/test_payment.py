import unittest
from payment_tools import full_evidence, safety_gate, REQUIRED

class SafetyTests(unittest.TestCase):
    def test_normal(self): self.assertEqual(safety_gate(full_evidence('P001'))['status'],'NO_ISSUE_FLAGGED')
    def test_risk(self): self.assertEqual(safety_gate(full_evidence('P002'))['status'],'REVIEW_REQUIRED')
    def test_mismatch(self): self.assertIn('Amount mismatch',safety_gate(full_evidence('P003'))['reasons'])
    def test_pending(self): self.assertIn('Settlement not paid',safety_gate(full_evidence('P004'))['reasons'])
    def test_dispute(self): self.assertIn('Dispute requires review',safety_gate(full_evidence('P005'))['reasons'])
    def test_split_refund(self): self.assertEqual(safety_gate(full_evidence('P006'))['status'],'NO_ISSUE_FLAGGED')
    def test_missing(self):
        for k in REQUIRED:
            evidence=full_evidence('P001'); del evidence[k]
            self.assertEqual(safety_gate(evidence)['status'],'REVIEW_REQUIRED')
    def test_wrong_currency(self):
        e=full_evidence('P001'); e['ledger']['currency']='USD'
        self.assertEqual(safety_gate(e)['status'],'REVIEW_REQUIRED')
    def test_invalid_amount(self):
        e=full_evidence('P001'); e['ledger']['gross']=1.2
        self.assertEqual(safety_gate(e)['status'],'REVIEW_REQUIRED')
    def test_unknown_case(self):
        with self.assertRaises(KeyError): full_evidence('UNKNOWN')

if __name__ == '__main__': unittest.main()
