import unittest
from temporal import run, parse, FILES, PAYMENTS

class PaymentTests(unittest.TestCase):
    def test_document(self):
        d=parse('FEE-02')
        self.assertEqual((d['published'],d['start'],d['page']),('2026-10-15','2026-11-01',2))
    def test_previous(self):
        s=run()
        self.assertEqual(s['current']['gap'],50000)
        self.assertEqual(s['historical']['gap'],0)
        self.assertEqual(s['chosen']['id'],'FEE-01')
    def test_first_day(self):
        s=run('T101')
        self.assertEqual(s['chosen']['id'],'FEE-02')
        self.assertEqual(s['historical']['gap'],0)
    def test_short(self):
        self.assertEqual(run('T102')['historical']['gap'],50000)
    def test_invalid_files(self):
        for mode in ('conflict','missing'):
            for case in PAYMENTS:
                s=run(case,mode)
                self.assertEqual(s['status'],'Human review')
                self.assertFalse(s['historical'])
    def test_overlap(self):
        self.assertEqual(run('T031','overlap')['status'],'Human review')
        self.assertEqual(run('T101','overlap')['status'],'Compared')
    def test_input(self):
        with self.assertRaises(ValueError):run('unknown')
