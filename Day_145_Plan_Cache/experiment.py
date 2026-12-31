"""Replay two requests to a read-only LangGraph workflow against a changing store."""
import json
import math
import sqlite3
from contextlib import closing
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from cases import BASE, PHRASES

DATA=json.loads((BASE/'payments.json').read_text())
VECTORS=json.loads((BASE/'vectors.json').read_text())
CUTOFF=0.95
MODES={'paid':'Payment settles','same':'Still pending','offline':'Source offline','revoked':'Access revoked'}
TESTS=[dict(pid=pid,first=first.format(pid),second=second.format(pid),
            kind='Repeat' if first==second else 'Rephrased')
       for pid,status in DATA.items() if status=='Pending'
       for first,alternative in PHRASES for second in (first,alternative)]

def similarity(x,y):
    dot=lambda a,b:math.fsum(i*j for i,j in zip(a,b,strict=True))
    return min(1.0,dot(x,y)/math.sqrt(dot(x,x)*dot(y,y)))

class Store:
    def __init__(self,db):
        self.db=db
        db.execute('CREATE TABLE payments(id TEXT PRIMARY KEY,status TEXT, version INTEGER)')
        db.executemany('INSERT INTO payments VALUES(?,?,1)',DATA.items())
        db.commit()
        self.online=True
        self.access=set(DATA)
        self.calls=0

    def change(self,pid,mode):
        # Only the fixture driver can change data. The workflow has one read tool.
        if mode=='paid':
            with self.db:
                self.db.execute("UPDATE payments SET status='Paid',version=version+1 WHERE id=?",(pid,))
        if mode=='offline':
            self.online=False
        if mode=='revoked':
            self.access.remove(pid)

    def lookup(self,pid):
        if pid not in self.access:
            return None
        self.calls+=1
        if not self.online:
            return None
        return self.db.execute('SELECT status,version FROM payments WHERE id=?',(pid,)).fetchone()

def make_plan():
    # Fixed intent in this experiment. Cache only an allow-listed tool descriptor.
    return {'tool':'lookup_settlement','schema':1,'parameter':'payment_id'}

class State(TypedDict,total=False):
    pid:str
    text:str
    method:str
    result:str
    revision:int
    hit:bool
    score:float
    plan:dict
    path:str
    builds:int

class Session:
    def __init__(self,store):
        self.store=store
        self.cache={}

    def ask(self,pid,text,method):
        if method not in ('answer','plan') or text not in VECTORS:
            raise ValueError('Unsupported request')
        calls=self.store.calls
        result=FLOW.invoke({'pid':pid,'text':text,'method':method,'builds':0,'hit':False},
                           config={'configurable':{'session':self}})
        return dict(status=result['result'],version=result.get('revision'),hit=result['hit'],
                    reads=self.store.calls-calls,builds=result['builds'],path=result['path'],
                    score=result.get('score'))

def authorize(s,config):
    session=config['configurable']['session']
    return {'path':'probe' if s['pid'] in session.store.access else 'deny'}

def deny(s):
    return dict(result='Withheld',path='Access denied')

def key(s):
    # A single tenant and user are fixed in this session.
    return ('analyst-07','Coral','status',s['pid'],s['method'])

def probe(s,config):
    session=config['configurable']['session']
    entry=session.cache.get(key(s))
    score=similarity(VECTORS[s['text']],VECTORS[entry['query']]) if entry else None
    if score is None or score<CUTOFF:
        return dict(path='build',score=score)
    if s['method']=='answer':
        return dict(hit=True,result=entry['result'],revision=entry['revision'],path='Cached answer',score=score)
    return dict(hit=True,plan=entry['plan'],path='execute',score=score)

def build(s):
    return dict(plan=make_plan(),builds=1)

def execute(s,config):
    session=config['configurable']['session']
    if s['plan']!={'tool':'lookup_settlement','schema':1,'parameter':'payment_id'}:
        return dict(result='Withheld',path='Unknown plan')
    row=session.store.lookup(s['pid'])
    if row is None:
        return dict(result='Unverified',path='Lookup unavailable')
    status,version=row
    if s['method']=='plan':
        session.cache[key(s)]={'query':s['text'],'plan':s['plan']}
    else:
        session.cache[key(s)]={'query':s['text'],'result':status,'revision':version}
    return dict(result=status,revision=version,path='Reused plan' if s['hit'] else 'New lookup')

g=StateGraph(State)
for node in (authorize,deny,probe,build,execute):
    g.add_node(node.__name__,node)
g.add_edge(START,'authorize')
g.add_conditional_edges('authorize',lambda s:s['path'])
g.add_conditional_edges('probe',lambda s:END if s['path']=='Cached answer' else s['path'])
g.add_edge('build','execute')
for n in ('execute','deny'):
    g.add_edge(n,END)
FLOW=g.compile()

def run(index=0,mode='paid'):
    if mode not in MODES or index not in range(len(TESTS)):
        raise ValueError('Unknown test')
    case=TESTS[index]
    pid=case['pid']
    with closing(sqlite3.connect(':memory:')) as db:
        store=Store(db)
        session=Session(store)
        def ask(q):
            return {m:session.ask(pid,q,m) for m in ('answer','plan')}
        first=ask(case['first'])
        store.change(pid,mode)
        second=ask(case['second'])
        expected={'paid':'Paid','same':'Pending','offline':'Unverified','revoked':'Withheld'}[mode]
        for v in second.values():
            v['correct']=v['status']==expected
        return dict(case=case,mode=mode,initial=first,repeat=second,expected=expected,threshold=CUTOFF)

def evaluate():
    results=[]
    for mode in MODES:
        rows=[run(i,mode)['repeat'] for i in range(len(TESTS))]
        summary=dict(mode=mode,count=len(rows))
        for m in ('answer','plan'):
            summary[m]=dict(correct=sum(r[m]['correct'] for r in rows),
                            reads=sum(r[m]['reads'] for r in rows),
                            hits=sum(r[m]['hit'] for r in rows))
        results.append(summary)
    return dict(summary=results,modes=MODES,cases=TESTS)

if __name__=='__main__':
    report=evaluate()
    print(report['summary'])
    report['runs']=[run(i,mode) for mode in MODES for i in range(len(TESTS))]
    (BASE/'results.json').write_text(json.dumps(report,indent=2))
