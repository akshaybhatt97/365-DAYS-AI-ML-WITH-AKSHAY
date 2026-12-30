"""Same user, same permissions, one cached answer, fixed status intent."""
from typing import TypedDict
import json, math
from langgraph.graph import StateGraph, START, END
from cases import BASE, CASES

DATA=json.loads((BASE/'payments.json').read_text())
VECTORS=json.loads((BASE/'vectors.json').read_text())
LIMITS=(80,85,90,95,98,99)

def similarity(x,y):
    dot=lambda a,b:math.fsum(i*j for i,j in zip(a,b,strict=True))
    return dot(x,y)/math.sqrt(dot(x,x)*dot(y,y))

class State(TypedDict,total=False):
    case:dict
    threshold:int
    entry:dict
    score:float
    baseline:dict
    scoped:dict

def read(pid):
    return dict(payment=pid,status=DATA[pid])

def warm(s):
    c=s['case']
    # Each trial starts with an empty cache and a successful source read.
    return {'entry':dict(query=c['first'],answer=read(c['first_id']))}

def probe(s):
    x=VECTORS[s['entry']['query']]
    y=VECTORS[s['case']['second']]
    return {'score':similarity(x,y)}

def resolve(s,require_id):
    cache=s['entry']['answer']
    target=s['case']['second_id']
    match=cache['payment']==target
    if require_id and not match:
        reason='Payment ID changed'
    elif s['score']<s['threshold']/100:
        reason='Below threshold'
    else:
        return dict(hit=True,reason='Similarity passed',**cache)
    return dict(hit=False,reason=reason,**read(target))

def baseline(s):
    return {'baseline':resolve(s,False)}

def scoped(s):
    return {'scoped':resolve(s,True)}

g=StateGraph(State)
for fn in (warm,probe,baseline,scoped):
    g.add_node(fn.__name__,fn)
g.add_edge(START,'warm')
g.add_edge('warm','probe')
for node in ('baseline','scoped'):
    g.add_edge('probe',node)
    g.add_edge(node,END)
graph=g.compile()

def run(index=0,threshold=95):
    if index not in range(len(CASES)) or threshold not in LIMITS:
        raise ValueError('Unsupported case or threshold')
    c=CASES[index]
    s=graph.invoke(dict(case=c,threshold=threshold))
    actual=read(c['second_id'])
    for k in ('baseline','scoped'):
        a=s[k]
        a['correct']=all(a[f]==actual[f] for f in actual)
    return {**s,'actual':actual,'index':index}

def evaluate():
    results=[]
    for t in LIMITS:
        rows=[run(i,t) for i in range(len(CASES))]
        same=[r for r in rows if r['case']['first_id']==r['case']['second_id']]
        other=[r for r in rows if r not in same]
        summary={'threshold':t,'same':len(same),'different':len(other)}
        for k in ('baseline','scoped'):
            summary[k]=dict(wrong=sum(not r[k]['correct'] for r in other),
                            reused=sum(r[k]['hit'] and r[k]['correct'] for r in same))
        results.append(summary)
    return {'summary':results,'cases':CASES}

if __name__=='__main__':
    report=evaluate()
    for row in report['summary']: print(row)
    report['trials']=[run(i,95) for i in range(len(CASES))]
    (BASE/'results.json').write_text(json.dumps(report,indent=2))
