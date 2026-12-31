from contextlib import closing
import unittest,sqlite3
from experiment import run, TESTS, Store, Session, MODES

class TestReplay(unittest.TestCase):
    def test_anchor(self):
        s=run()
        self.assertEqual(s['case']['first'],s['case']['second'])
        self.assertEqual(s['initial']['plan']['status'],'Pending')
        self.assertEqual(s['repeat']['answer']['status'],'Pending')
        self.assertEqual(s['repeat']['plan']['status'],'Paid')
        self.assertEqual(s['repeat']['plan']['version'],2)
        self.assertEqual(s['repeat']['plan']['builds'],0)

    def test_pairs(self):
        for i in range(len(TESTS)):
            for mode in MODES:
                with self.subTest(index=i,mode=mode):
                    s=run(i,mode)
                    a,b=s['repeat']['answer'],s['repeat']['plan']
                    self.assertEqual(a['hit'],b['hit'])
                    self.assertEqual(b['reads'],int(mode!='revoked'))
                    self.assertEqual(a['reads'],int(not a['hit'] and mode!='revoked'))
                    self.assertTrue(b['correct'])
                    if mode=='same': self.assertEqual(a['status'],'Pending')
                    if mode=='revoked':self.assertEqual(a['status'],'Withheld')
                    if mode=='offline':self.assertEqual(b['status'],'Unverified')
                    if mode=='paid':self.assertEqual(b['status'],'Paid')

    def test_no_payload_in_plan(self):
        with closing(sqlite3.connect(':memory:')) as db:
            session=Session(Store(db))
            session.ask('P004',TESTS[0]['first'],'plan')
            entry=next(iter(session.cache.values()))
            self.assertEqual(set(entry),{'query','plan'})
            self.assertEqual(set(entry['plan']),{'tool','parameter','schema'})

    def test_invalid_descriptor(self):
        with closing(sqlite3.connect(':memory:')) as db:
            session=Session(Store(db))
            session.ask('P004',TESTS[0]['first'],'plan')
            next(iter(session.cache.values()))['plan']['schema']=2
            self.assertEqual(session.ask('P004',TESTS[0]['first'],'plan')['status'],'Withheld')

    def test_revoked(self):
        with closing(sqlite3.connect(':memory:')) as db:
            store=Store(db)
            session=Session(store)
            store.change('P004','revoked')
            result=session.ask('P004',TESTS[0]['first'],'plan')
            self.assertEqual(result['status'],'Withheld')
            self.assertEqual(store.calls,0)

    def test_invalid_case(self):
        for i,m in [(-1,'paid'),(24,'same'),(0,'unknown')]:
            with self.assertRaises(ValueError): run(i,m)
