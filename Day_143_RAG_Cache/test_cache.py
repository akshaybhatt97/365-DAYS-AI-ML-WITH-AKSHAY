import json
import unittest
from experiment import Copilot,Store,TOPICS,TTL,run,replay,evaluate,QUESTIONS,DOCS

class CacheTests(unittest.TestCase):
    def test_full_matrix(self):
        for t in TOPICS:
            for mode in ['revoked','deleted','offline','same','updated','expired']:
                with self.subTest(topic=t,mode=mode):
                    store,first,both=replay(t,mode)
                    self.assertEqual(first[0]['source'],QUESTIONS[t][2])
                    self.assertEqual(first[0]['text'],first[1]['text'])
                    self.assertEqual(both['ttl']['text'],first[0]['text'])
                    final=both['checked']
                    if mode in ('revoked','deleted','offline'):
                        self.assertEqual((final['result'],final['source'],final['text']),('Withheld','',''))
                    else:
                        self.assertEqual(final['text'],store.docs[first[0]['source']]['body'])
                        self.assertEqual(final['revision'],2 if mode=='updated' else 1)
                        self.assertEqual(final['cache'],'Expired' if mode=='expired' else 'Hit')
    def test_revoke_persists(self):
        store=Store()
        app=Copilot(store,True)
        store.event('revoked',app.ask('split',0)['source'])
        for t in (1,10,TTL,TTL+90):
            self.assertFalse(app.ask('split',t)['text'])
            self.assertFalse(app.entries)
    def test_expiry_boundary(self):
        app=Copilot(Store(),True)
        for t,state in [(0,'Miss'),(TTL-1,'Hit'),(TTL,'Expired')]:
            self.assertEqual(app.ask('rate',t)['cache'],state)
    def test_no_initial_grant(self):
        app=Copilot(Store(),True)
        self.assertFalse(app.ask('hold',0)['text'])
        self.assertFalse(app.entries)
    def test_outage_recovery(self):
        store=Store()
        app=Copilot(store,True)
        app.ask('rate',0)
        store.available=False
        self.assertFalse(app.ask('rate',1)['text'])
        store.available=True
        self.assertEqual(app.ask('rate',2)['cache'],'Miss')
    def test_report_excludes_content(self):
        report=evaluate()
        self.assertEqual(len(report['trials']),30)
        for d in DOCS:
            for f in ('id','body'):
                self.assertNotIn(d[f],json.dumps(report))
    def test_bad_scenario(self):
        with self.assertRaises(ValueError):run('split','bogus')
