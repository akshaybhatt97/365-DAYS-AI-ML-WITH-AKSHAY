import unittest
from rag import run
class RagTests(unittest.TestCase):
    def test_status(self):
        self.assertEqual(len(run(task='status')['steps']),1)
    def test_split(self):
        self.assertIn('Matched',run('P006')['answer'])
    def test_amount(self):
        self.assertIn('500.00 short',run()['answer'])
    def test_stop(self):
        for r in [run(task='cause'),run('P004'),run(missing=True)]:
            self.assertEqual(r['status'],'Abstained')
    def test_early(self):
        self.assertEqual(run(agent=lambda q,h:dict(action='answer'))['status'],'Abstained')
    def test_model_contract(self):
        def model(q,h):
            if len(h)==1:return dict(action='search',query='LED-P003')
            return dict(action='answer',answer='Short',citations=['RAIL-P003','LED-P003'])
        self.assertEqual(run(agent=model)['draft'],'Short')
    def test_wrong_case(self):
        self.assertEqual(run(agent=lambda q,h:dict(action='search',query='LED-P002'))['status'],'Abstained')
