import unittest
from tickets import replay, create
class Tickets(unittest.TestCase):
    def test_loss(self):
        a,b=replay()['results']
        self.assertEqual((a['tickets'],b['tickets']),(3,1))
        self.assertEqual([x['response'] for x in b['events']],['Lost','Lost','Received'])
        self.assertEqual(len(set(x['ticket'] for x in b['events'])),1)
    def test_parallel(self):
        a,b=replay('parallel')['results']
        self.assertEqual((a['tickets'],b['tickets']),(8,1))
        self.assertEqual(sum(e['outcome']=='Replayed' for e in b['events']),7)
    def test_conflict(self):
        b=replay('changed')['results'][1]
        self.assertEqual(b['tickets'],1)
        self.assertEqual(b['events'][1]['outcome'],'Conflict')
    def test_gate(self):
        with self.assertRaises(ValueError):
            create(None,'demo','test',{'status':'NO_ISSUE_FLAGGED'})
