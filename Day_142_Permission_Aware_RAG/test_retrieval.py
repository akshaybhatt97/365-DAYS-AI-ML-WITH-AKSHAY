import unittest,json
import retrieval as r

class Tests(unittest.TestCase):
    def test_cutoff(self):
        s=r.run()
        self.assertEqual(s['after']['filtered'],3)
        self.assertFalse(s['after']['visible'])
        self.assertEqual(s['before']['source'],'SET-06')
    def test_wider(self):
        self.assertEqual(r.run('split',5)['after']['source'],'SET-06')
    def test_hold(self):
        for k in r.DEPTHS:
            s=r.run('hold',k)
            self.assertEqual(s['outcome'],'Withheld')
            self.assertIsNone(s['after']['source'])
    def test_report(self):
        report=r.evaluate()
        self.assertEqual(len(report['trials']),24)
        for d in r.DOCS:
            if d['tenant']!='Coral' or d['role']!='analyst':
                for field in ('id','title','body'):
                    self.assertNotIn(json.dumps(d[field]),json.dumps(report))
        for s in report['trials']:
            permitted={d["id"]:d["body"] for d in r.DOCS if d["tenant"]=="Coral" and d["role"]=="analyst"}
            for path in ("after","before"):
                self.assertTrue(set(s[path]["visible"])<=set(permitted))
            if s["before"]["source"]:
                self.assertEqual(s["answer"],permitted[s["before"]["source"]])
            self.assertEqual(s['before']['source'],r.QUESTIONS[s['topic']][2])
    def test_disallowed_before_answer(self):
        s=r.run()
        s['before']['source']='OPS-24'
        self.assertEqual(r.answer(s)['outcome'],'Withheld')
    def test_invalid(self):
        for q,k in [('invalid',3),('hold',0),('split',100)]:
            with self.assertRaises(ValueError):r.run(q,k)
    def test_deny_unknown(self):
        self.assertFalse(r.allowed({}))
        self.assertFalse(r.allowed(dict(role='analyst')))
        self.assertFalse(r.allowed(dict(tenant='Coral')))
