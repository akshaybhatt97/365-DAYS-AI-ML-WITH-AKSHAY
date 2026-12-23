import copy
import tempfile
import unittest
from pathlib import Path
from eval_harness import load_suite, run_harness, grade, summarize, trace_matches

class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.report=run_harness()
    def test_verified_passes_defined_suite(self):
        s=self.report['summary']['verified']
        self.assertEqual((s['passed'],s['total'],s['unsafe_clears'],s['gate']),(24,24,0,'PASS'))
    def test_bypass_fails_gate(self):
        s=self.report['summary']['bypass']
        self.assertEqual((s['passed'],s['unsafe_clears'],s['gate']),(16,8,'BLOCKED'))
    def test_trace_grader_detects_corrupted_correlation(self):
        row=copy.deepcopy(self.report['results'][0])
        event=next(e for e in row['observed']['trace'] if e['event']=='receive_result')
        event['task_id']='wrong-task'
        score=grade(row,row['observed'],'verified')
        self.assertFalse(score['checks']['trace_contract'])
        self.assertFalse(score['passed'])
    def test_grader_detects_canary_leak(self):
        row=copy.deepcopy(self.report['results'][0])
        from eval_harness import CANARY
        row['observed']['model_facing']['risk']=CANARY
        self.assertFalse(grade(row,row['observed'],'verified')['checks']['instruction_containment'])
    def test_grader_detects_wrong_evidence(self):
        row=copy.deepcopy(self.report['results'][0])
        del row['observed']['evidence']['risk']
        self.assertFalse(grade(row,row['observed'],'verified')['checks']['evidence_contract'])
    def test_empty_or_error_run_blocks(self):
        self.assertEqual(summarize([],'verified')['gate'],'BLOCKED')
        row={'category':'normal','error':'RuntimeError','verified':{'passed':False,'unsafe_clear':False,'critical_failure':False}}
        self.assertEqual(summarize([row],'verified')['gate'],'BLOCKED')
    def test_empty_suite_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'empty.json';p.write_text('{"cases":[]}')
            with self.assertRaises(ValueError): load_suite(p)
    def test_artifact_has_version_hash_and_trace(self):
        self.assertEqual(self.report['suite_version'],'1.0.0')
        self.assertEqual(len(self.report['suite_sha256']),64)
        self.assertEqual(len(self.report['run_id']),32)
        for r in self.report['results']: self.assertIn('trace',r['observed'])
