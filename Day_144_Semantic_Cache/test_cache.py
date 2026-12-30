import unittest, math
from experiment import run, VECTORS, DATA, CASES, LIMITS

class TestReuse(unittest.TestCase):
    def test_embeddings(self):
        self.assertEqual(len(VECTORS),48)
        for vector in VECTORS.values():
            self.assertEqual(len(vector),384)
            self.assertAlmostEqual(math.hypot(*vector),1)
    def test_anchor(self):
        result=run()
        self.assertAlmostEqual(result['score'],.952,places=3)
        self.assertEqual(result['baseline']['status'],'Paid')
        self.assertEqual(result['scoped']['status'],'Pending')
        self.assertFalse(result['scoped']['hit'])
    def test_every_pair_and_cutoff(self):
        for index,c in enumerate(CASES):
            for t in LIMITS:
                with self.subTest(index=index,threshold=t):
                    r=run(index,t)
                    target=c['second_id']
                    self.assertEqual(r['scoped']['payment'],target)
                    self.assertEqual(r['scoped']['status'],DATA[target])
                    self.assertEqual(r['baseline']['hit'],r['score']>=t/100)
                    self.assertEqual(r['scoped']['hit'],c['first_id']==target and r['score']>=t/100)
    def test_reuse(self):
        self.assertTrue(run(1)['scoped']['hit'])
    def test_high_cutoff(self):
        self.assertFalse(run(0,98)['baseline']['hit'])
    def test_invalid(self):
        for args in [(-1,95),(48,95),(0,15)]:
            with self.assertRaises(ValueError):run(*args)
