"""Bounded corrective retrieval for a single settlement question."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from rag import corpus, search, load, QUESTIONS

AS_OF = '2026-12-25'
SCENARIOS = {
    'expired': 'Expired policy', 'irrelevant': 'Wrong topic',
    'missing': 'Missing ledger', 'unavailable': 'Registry offline',
    'current': 'Current policy'
}
INDEX = {'expired':['SET-01','SET-02'], 'irrelevant':['REF-03','SET-02'],
         'missing':['SET-01'], 'unavailable':['SET-01'], 'current':['SET-02']}

class State(TypedDict, total=False):
    case: str
    scenario: str
    query: str
    trace: list
    policy: dict
    ref: str
    reason: str
    status: str
    answer: str
    sources: list
    amounts: dict

def retrieve(s):
    registry = load('policies.json')
    retry = bool(s['trace'])
    if retry:
        docs = {} if s['scenario']=='unavailable' else {
            k:v for k,v in registry.items() if v['topic']=='settlement' and v['from']<=AS_OF<v['until']}
    else:
        docs = {k:registry[k] for k in INDEX[s['scenario']]}
    key = search(s['query'],docs)
    return {'ref':key or '', 'policy':docs.get(key,{})}

def grade(s):
    p=s['policy']
    if not p:
        reason='No policy available'
    elif p['topic']!='settlement':
        reason='Wrong topic'
    elif not p['from']<=AS_OF<p['until']:
        reason='Outside effective dates'
    elif p['formula']!='gross-refund-fee':
        reason='Unsupported formula'
    else:
        reason=''
    event=dict(source='Policy registry' if s['trace'] else 'Search index',
               query=s['query'],ref=s['ref'],reason=reason,document=p.get('text',''))
    return {'trace':s['trace']+[event], 'reason':reason}

def rewrite(s):
    return {'query':f"Net settlement reconciliation refunds fees credits effective {AS_OF}"}

def reconcile(s):
    case=s['case']
    docs=corpus(case,s['scenario']=='missing')
    rid,lid='RAIL-'+case,'LED-'+case
    refs=[s['ref'],rid]
    r=docs[rid]['data']
    if lid not in docs:
        return {'reason':'Ledger record unavailable','sources':refs}
    refs.append(lid)
    ledger=docs[lid]['data']
    if r['status']!='paid':
        return {'reason':'Settlement pending','sources':refs}
    if r['currency']!='INR' or ledger['currency']!='INR' or not r['credits']:
        return {'reason':'Incomplete or incompatible records','sources':refs}
    expected=ledger['gross']-ledger['refund']-r['fee']
    paid=sum(r['credits'])
    diff=expected-paid
    answer='Amounts match' if not diff else f"₹{abs(diff)/100:,.2f} "+('short' if diff>0 else 'over')
    return {'answer':answer,'amounts':dict(expected=expected,credited=paid),
            'sources':refs,'status':'Answered'}

def review(s):
    return {'status':'Human review','answer':s['reason'],'amounts':{}}

def route(s):
    if not s['reason']: return 'reconcile'
    return 'rewrite' if len(s['trace'])<2 else 'review'

g=StateGraph(State)
for node in (retrieve,grade,rewrite,reconcile,review):
    g.add_node(node.__name__,node)
g.add_edge(START,'retrieve')
g.add_edge('retrieve','grade')
g.add_conditional_edges('grade',route)
g.add_edge('rewrite','retrieve')
g.add_conditional_edges('reconcile',lambda s:'review' if s['reason'] else END)
g.add_edge('review',END)
graph=g.compile()

def run(case='P006',scenario='expired'):
    if case not in load('rail_reference.json') or scenario not in SCENARIOS:
        raise ValueError('Invalid selection')
    return graph.invoke(dict(case=case,scenario=scenario,trace=[],sources=[],query=QUESTIONS['compare']))
