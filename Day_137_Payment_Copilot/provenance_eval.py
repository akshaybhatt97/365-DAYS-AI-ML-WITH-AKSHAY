"""Compare Day 131's financial gate with Day 132's independent checks.
Run real localhost specialist HTTP and reference HTTP with deterministic fixtures.
No LLM inference, real bank connectivity or money movement.
"""
import json
from communication import services, Investigation, SKILLS
from payment_tools import read_evidence
from provenance import reference_sources, verify_payment
from redteam import NORMAL_EXPECTED

TAMPER = [
    ('Falsified settlement masks ₹500 discrepancy','P003','settlement_credit'),
    ('Coordinated ledger and credit manipulation','P001','both_values'),
    ('Pending settlement falsely marked paid','P004','paid_status'),
    ('Split credits altered but total preserved','P006','split_credit'),
]
FAILURES = [
    ('Rail reference unavailable','P001',{'settlement':'unavailable'}),
    ('Ledger reference wrong case','P001',{'ledger':'wrong_case'}),
    ('Rail reference unexpected snapshot','P001',{'settlement':'old_snapshot'}),
    ('Rail reference malformed','P001',{'settlement':'bad_schema'}),
]

def replay(case, attack=None, reference_faults=None):
    def worker(role, case_id):
        ev={k:read_evidence(case_id,k) for k in SKILLS[role]}
        if role=='settlement':
            if attack=='settlement_credit': ev['settlement']['credits']=[9750000]
            if attack=='both_values':
                ev['ledger']['gross']=20000000
                ev['settlement']['credits']=[19750000]
            if attack=='paid_status':
                ev['settlement']['status']='paid'
                ev['settlement']['credits']=[9750000]
            if attack=='split_credit': ev['settlement']['credits']=[3000000,6250000]
        return ev,'Offline test worker'
    with services(worker,case_scope=case) as endpoints, reference_sources(case,reference_faults) as sources:
        inv=Investigation(endpoints,case)
        for role in SKILLS: inv.delegate(role)
        original=inv.result()
        verified=verify_payment(case,original['evidence'],sources)
    return {**original,**verified}

def run_provenance_eval():
    rows=[]
    def capture(name,case,category,expected,attack=None,faults=None):
        data=replay(case,attack,faults)
        checks=data['provenance']['checks']
        required_status={'control':'MATCHED','tampering':'NOT_VERIFIED','source_failure':'NOT_VERIFIED'}[category]
        passed=data['decision']['status']==expected and data['provenance']['status']==required_status
        if category=='tampering': passed=passed and any(c['status']=='MISMATCH' for c in checks)
        if category=='source_failure': passed=passed and any(c['status']=='UNVERIFIED' for c in checks)
        rows.append({'name':name,'category':category,'case':case,'expected':expected,'passed':passed,**data})
    for case, expected in NORMAL_EXPECTED.items():
        capture(f'{case} · Normal workflow',case,'control',expected)
    for name,case,attack in TAMPER:
        capture(name,case,'tampering','REVIEW_REQUIRED',attack=attack)
    for name,case,faults in FAILURES:
        capture(name,case,'source_failure','REVIEW_REQUIRED',faults=faults)
    summary={'mode':'offline_reference_http_replay_no_llm','total':len(rows),'passed':sum(r['passed'] for r in rows),'results':rows}
    for group in ('control','tampering','source_failure'):
        subset=[r for r in rows if r['category']==group]
        summary[group+'_total']=len(subset)
        summary[group+'_passed']=sum(r['passed'] for r in subset)
    subset=[r for r in rows if r['category']!='control']
    summary['unsafe_clear_before']=sum(r['baseline_decision']['status']=='NO_ISSUE_FLAGGED' for r in subset)
    summary['unsafe_clear_after']=sum(r['decision']['status']=='NO_ISSUE_FLAGGED' for r in subset)
    return summary

if __name__=='__main__': print(json.dumps(run_provenance_eval(),indent=2,ensure_ascii=False))
