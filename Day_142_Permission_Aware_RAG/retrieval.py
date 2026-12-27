"""Two retrieval paths. Gold labels are read only by the evaluation harness."""
from pathlib import Path
import csv, json, sqlite3
from contextlib import closing
from typing import TypedDict
from langgraph.graph import START, END, StateGraph

BASE = Path(__file__).resolve().parent
with (BASE/'policies.csv').open() as f:
    DOCS = list(csv.DictReader(f))
QUESTIONS = json.loads((BASE/'queries.json').read_text())
DEPTHS = (1,2,3,5)
# Single demo identity, fixed on the server.
TENANT, ROLE = 'Coral', 'analyst'

def search(terms, depth, scoped, docs):
    query=' OR '.join('"'+term+'"' for term in terms.split())
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('CREATE VIRTUAL TABLE idx USING fts5(id UNINDEXED, tenant UNINDEXED, role UNINDEXED, title, body)')
        db.executemany('INSERT INTO idx VALUES(:id,:tenant,:role,:title,:body)',docs)
        condition='AND tenant=? AND role=?' if scoped else ''
        params=(query,TENANT,ROLE,depth) if scoped else (query,depth)
        # Keep the same BM25 corpus statistics and ordering in both paths.
        rows=db.execute(f"""SELECT id FROM idx WHERE idx MATCH ? {condition}
                             ORDER BY bm25(idx), id LIMIT ?""",params).fetchall()
        return [r[0] for r in rows]

def allowed(d):
    return d.get('tenant')==TENANT and d.get('role')==ROLE

def compare(topic,depth,scoped,docs):
    ids=search(QUESTIONS[topic][1],depth,scoped,docs)
    # No inaccessible text or source IDs enter graph state.
    permitted={d['id']:d for d in docs if allowed(d)}
    safe=[permitted[k] for k in ids if k in permitted]
    relevant=[d for d in safe if d['topic']==topic]
    return dict(candidates=len(ids),filtered=len(ids)-len(safe),
                visible=[d['id'] for d in safe],source=relevant[0]['id'] if relevant else None)

class State(TypedDict,total=False):
    topic:str
    depth:int
    question:str
    after:dict
    before:dict
    outcome:str
    answer:str

def late(s):
    return {'after':compare(s['topic'],s['depth'],False,DOCS)}

def early(s):
    return {'before':compare(s['topic'],s['depth'],True,DOCS)}

def answer(s):
    # Final authorization check at the point where the excerpt is released.
    rows=[d for d in DOCS if d['id']==s['before']['source']
          and allowed(d) and d['topic']==s['topic']]
    if len(rows)!=1:
        return abstain(s)
    return dict(outcome='Source found',answer=rows[0]['body'])

def abstain(s):
    return dict(outcome='Withheld',answer='No applicable policy is available for this request.')

g=StateGraph(State)
for f in (early,late,answer,abstain):
    g.add_node(f.__name__,f)
for node in ('early','late'):
    g.add_edge(START,node)
g.add_conditional_edges('early', lambda s:'answer' if s['before']['source'] else 'abstain')
for node in ('answer','abstain','late'):
    g.add_edge(node,END)
graph=g.compile()

def run(topic='split',depth=3):
    if topic not in QUESTIONS or depth not in DEPTHS:
        raise ValueError('Invalid experiment')
    return graph.invoke(dict(topic=topic,depth=depth,question=QUESTIONS[topic][0]))

def evaluate():
    trials=[run(q,k) for k in DEPTHS for q in QUESTIONS]
    summary=[]
    for k in DEPTHS:
        rows=[r for r in trials if r['depth']==k and QUESTIONS[r['topic']][2]]
        counts={path:sum(r[path]['source']==QUESTIONS[r['topic']][2] for r in rows)
                for path in ('after','before')}
        summary.append(dict(depth=k,total=len(rows),**counts))
    return dict(summary=summary,trials=trials)

if __name__=='__main__':
    report=evaluate()
    print(report['summary'])
    print(run())
    (BASE/'results.json').write_text(json.dumps(report,indent=2))
