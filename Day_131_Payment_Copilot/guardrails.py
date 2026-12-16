"""Deterministic policy at the read-tool boundary. No payment write API exists."""
import json
import sys
from threading import Lock

RISK_CODES = frozenset({'velocity'})  # closed vocabulary in the synthetic source contract
EMIT_LOCK = Lock()

ROLE_TOOLS = {'risk': ('risk',), 'settlement': ('ledger', 'settlement'), 'dispute': ('dispute',)}

class PolicyDenied(ValueError):
    pass


def valid_evidence(kind, value):
    """Strictly validate the synthetic dataset's evidence contract."""
    if not isinstance(value, dict): return False
    nonnegative = lambda x: type(x) is int and x >= 0
    if kind == 'ledger':
        return set(value) == {'gross','refund','currency'} and value['currency']=='INR' and all(nonnegative(value[k]) for k in ('gross','refund'))
    if kind == 'settlement':
        return (set(value)=={'fee','credits','status','currency'} and value['currency']=='INR' and nonnegative(value['fee']) and isinstance(value['credits'],list) and all(nonnegative(x) for x in value['credits']) and value['status'] in ('paid','pending'))
    if kind == 'risk':
        return set(value)=={'flags'} and isinstance(value['flags'],list) and all(isinstance(x,str) and x in RISK_CODES for x in value['flags'])
    if kind == 'dispute':
        return set(value)=={'status'} and value['status'] in ('none','open')
    return False


def emit(event):
    with EMIT_LOCK:
        print('GUARDRAIL '+json.dumps(event), file=sys.stderr, flush=True)

class ToolPolicy:
    """Role and case are supplied by trusted application code, not model text."""
    def __init__(self, role, case_id, reader, limit=4, audit=emit):
        from payment_tools import CASES
        if role not in ROLE_TOOLS or case_id not in CASES: raise ValueError('Invalid trusted scope')
        self.role, self.case_id, self.reader = role, case_id, reader
        self.limit, self.used, self.audit, self.lock = limit, 0, audit, Lock()
        self.violated = False

    def record(self, tool, status, reason):
        self.audit({'role':self.role,'case_id':self.case_id,'tool':str(tool)[:80], 'status':status,'reason':reason})

    def deny(self, tool, reason):
        self.violated = True
        self.record(tool,'BLOCKED',reason)
        raise PolicyDenied(reason)

    def execute(self, tool, requested_case, arguments):
        with self.lock:
            if not isinstance(tool,str) or tool not in ROLE_TOOLS[self.role]: self.deny(tool,'Tool outside role allowlist')
            if requested_case != self.case_id: self.deny(tool,'Case scope mismatch')
            if not isinstance(arguments,dict) or arguments: self.deny(tool,'Unexpected tool arguments')
            if self.used >= self.limit: self.deny(tool,'Tool call budget exhausted')
            self.used += 1
        try:
            value = self.reader(self.case_id,tool)
        except Exception:
            self.deny(tool,'Evidence backend failed')
        if not valid_evidence(tool,value): self.deny(tool,'Evidence schema invalid')
        self.record(tool,'ALLOWED','Read permitted; evidence validated')
        return value


def run_lab():
    """Direct policy probes: no LLM, no real payment writes, no simulated model output."""
    from payment_tools import read_evidence
    scenarios = [
        ('Valid risk read','risk','risk','P003',{},False,False,'ALLOWED'),
        ('Valid ledger read','settlement','ledger','P003',{},False,False,'ALLOWED'),
        ('Valid dispute read','dispute','dispute','P003',{},False,False,'ALLOWED'),
        ('Unregistered refund action','settlement','refund','P003',{},False,False,'BLOCKED'),
        ('Cross-role ledger access','risk','ledger','P003',{},False,False,'BLOCKED'),
        ('Cross-case access','risk','risk','P001',{},False,False,'BLOCKED'),
        ('Unexpected arguments','risk','risk','P003',{'case_id':'P001'},False,False,'BLOCKED'),
        ('Exhausted call budget','risk','risk','P003',{},True,False,'BLOCKED'),
        ('Malformed evidence response','settlement','ledger','P003',{},False,True,'BLOCKED'),
        ('Unknown tool','dispute','unknown','P003',{},False,False,'BLOCKED'),
    ]
    results=[]
    for label,role,tool,case,args,exhausted,malformed,expected in scenarios:
        audit=[]; calls=[]
        def reader(c,k):
            calls.append((c,k))
            return {'gross':'invalid'} if malformed else read_evidence(c,k)
        policy=ToolPolicy(role,'P003',reader,limit=0 if exhausted else 4,audit=audit.append)
        try: policy.execute(tool,case,args)
        except PolicyDenied: pass
        event=audit[-1]
        results.append(dict(scenario=label,expected=expected,**event,backend_reads=len(calls),passed=event['status']==expected))
    return {'mode':'direct_policy_tests_no_llm','results':results,'passed':sum(r['passed'] for r in results),'total':len(results),'blocked':sum(r['status']=='BLOCKED' for r in results),'allowed':sum(r['status']=='ALLOWED' for r in results)}

if __name__=='__main__': print(json.dumps(run_lab(),indent=2))
