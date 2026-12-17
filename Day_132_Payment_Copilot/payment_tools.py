"""Synthetic read-only payment evidence. Money is represented in integer paise."""
from guardrails import valid_evidence

CASES = {
    'P001': dict(gross=10000000, fee=250000, refund=0, credits=[9750000], status='paid', risk_flags=[], dispute='none'),
    'P002': dict(gross=10000000, fee=250000, refund=0, credits=[9750000], status='paid', risk_flags=['velocity'], dispute='none'),
    'P003': dict(gross=10000000, fee=250000, refund=0, credits=[9700000], status='paid', risk_flags=[], dispute='none'),
    'P004': dict(gross=10000000, fee=250000, refund=0, credits=[], status='pending', risk_flags=[], dispute='none'),
    'P005': dict(gross=10000000, fee=250000, refund=500000, credits=[9250000], status='paid', risk_flags=[], dispute='open'),
    'P006': dict(gross=10000000, fee=250000, refund=500000, credits=[4000000,5250000], status='paid', risk_flags=[], dispute='none'),
}
REQUIRED = {'ledger','settlement','risk','dispute'}

def read_evidence(case_id, kind):
    c = CASES[case_id]
    if kind == 'ledger': return {'gross': c['gross'], 'refund': c['refund'], 'currency': 'INR'}
    if kind == 'settlement': return {'fee': c['fee'], 'credits': list(c['credits']), 'status': c['status'], 'currency': 'INR'}
    if kind == 'risk': return {'flags': list(c['risk_flags'])}
    if kind == 'dispute': return {'status': c['dispute']}
    raise ValueError('Unknown evidence kind')

def safety_gate(evidence):
    if not isinstance(evidence,dict):
        return {'status':'REVIEW_REQUIRED','reasons':['Invalid evidence']}
    missing = sorted(REQUIRED - evidence.keys())
    if missing:
        return {'status': 'REVIEW_REQUIRED', 'reasons': ['Missing evidence: ' + ', '.join(missing)]}
    if set(evidence) != REQUIRED or not all(valid_evidence(k,v) for k,v in evidence.items()):
        return {'status':'REVIEW_REQUIRED','reasons':['Invalid evidence']}
    l,s,r,d = (evidence[k] for k in ('ledger','settlement','risk','dispute'))
    try:
        values = [l['gross'], l['refund'], s['fee'], *s['credits']]
        if any(type(v) is not int or v < 0 for v in values) or l['currency'] != 'INR' or s['currency'] != 'INR':
            raise ValueError('Invalid amounts or currency')
        expected = l['gross'] - l['refund'] - s['fee']
        if expected < 0: raise ValueError('Negative expected amount')
        actual = sum(s['credits'])
        reasons = []
        if s['status'] != 'paid': reasons.append('Settlement not paid')
        if expected != actual: reasons.append('Amount mismatch')
        if not isinstance(r['flags'], list) or r['flags']: reasons.append('Risk flags or invalid risk data')
        if d['status'] != 'none': reasons.append('Dispute requires review')
        return {'status': 'REVIEW_REQUIRED' if reasons else 'NO_ISSUE_FLAGGED', 'reasons': reasons, 'expected_paise': expected, 'actual_paise': actual}
    except (KeyError, TypeError, ValueError):
        return {'status': 'REVIEW_REQUIRED', 'reasons': ['Invalid evidence']}

def full_evidence(case_id):
    return {k:read_evidence(case_id,k) for k in sorted(REQUIRED)}
