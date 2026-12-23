import unittest,random
from retries import compare, RetryReader, HTTPError
class RetryTests(unittest.TestCase):
    def test_recovery(self):
        a,b,c=compare()
        self.assertEqual([a['reviews'],b['reviews'],c['reviews']],[20,0,0])
        self.assertLess(c['peak'],b['peak'])
        self.assertEqual(b['clients'][0]['events'],[[0,503],[50,503],[150,200]])
    def test_down(self):
        for r in compare('down',3):
            self.assertEqual((r['reviews'],r['calls']),(3,12))
    def test_business(self):
        for r in compare('mismatch',3):
            self.assertEqual((r['reviews'],r['calls']),(3,3))
    def test_bad_request(self):
        def read(*args):
            raise HTTPError('local',400,'Bad request',{},None)
        reader=RetryReader('Immediate',random.Random())
        with self.assertRaises(HTTPError):
            reader.call(read,None,'settlement','P001')
        self.assertEqual(len(reader.events),1)
