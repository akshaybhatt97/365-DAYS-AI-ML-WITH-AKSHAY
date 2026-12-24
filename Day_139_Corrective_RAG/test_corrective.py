import unittest
from corrective import run, SCENARIOS

class Correction(unittest.TestCase):
    def test_matrix(self):
        for i in range(1,7):
            for mode in SCENARIOS:
                with self.subTest(case=i,scenario=mode):
                    r=run(f'P00{i}',mode)
                    self.assertEqual(len(r['trace']),1 if mode=='current' else 2)
                    review=i==4 or mode in ('missing','unavailable')
                    self.assertEqual(r['status'],'Human review' if review else 'Answered')
                    self.assertNotIn('SET-01',r['sources'])
                    self.assertNotIn('REF-03',r['sources'])
                    if review:
                        self.assertFalse(r['amounts'])
                    else:
                        self.assertIn('SET-02',r['sources'])
                        self.assertEqual(r['answer'],'₹500.00 short' if i==3 else 'Amounts match')
    def test_refund(self):
        self.assertEqual(run()['amounts'],dict(expected=9250000,credited=9250000))
    def test_invalid(self):
        with self.assertRaises(ValueError):run('unknown')
