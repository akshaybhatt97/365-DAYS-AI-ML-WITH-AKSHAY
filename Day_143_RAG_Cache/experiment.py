"""Local replay of exact-answer cache reads with a controlled clock."""
from dataclasses import dataclass
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
import json
from retrieval import BASE, DOCS, QUESTIONS, TENANT, ROLE, compare, allowed

TTL = 300
TOPICS = ('split','rate','refund','pending','dispute')
MODES = {'revoked':'Access revoked','same':'No change','updated':'Policy revised',
         'deleted':'Source deleted','offline':'Access check unavailable','expired':'Cache expired'}
PRINCIPAL = 'analyst-07'

@dataclass(frozen=True)
class Entry:
    source: str
    revision: int
    text: str
    expires: int

class Store:
    def __init__(self):
        self.docs = {d['id']:dict(d,revision=1) for d in DOCS}
        self.revoked = set()
        self.available = True

    def permitted(self, principal, source):
        d=self.docs.get(source)
        return bool(self.available and principal==PRINCIPAL and d and allowed(d)
                    and (principal,source) not in self.revoked)

    def event(self, mode, source):
        if mode=='revoked':
            self.revoked.add((PRINCIPAL,source))
        elif mode=='updated':
            doc=self.docs[source]
            doc['revision']+=1
            doc['body']+=' Record the reviewer ID.'
        elif mode=='deleted':
            del self.docs[source]
        elif mode=='offline':
            self.available=False

class Request(TypedDict,total=False):
    topic:str
    now:int
    branch:str
    cache:str
    reason:str
    result:str
    revision:int
    text:str
    source:str

class Copilot:
    def __init__(self,store,guard):
        self.store=store
        self.guard=guard
        self.entries={}
        g=StateGraph(Request)
        for fn in (self.probe,self.validate,self.retrieve,self.release,self.withhold):
            g.add_node(fn.__name__,fn)
        g.add_edge(START,'probe')
        for name in ('probe','validate','retrieve'):
            g.add_conditional_edges(name,lambda s:s['branch'])
        for name in ('release','withhold'):
            g.add_edge(name,END)
        self.graph=g.compile()

    def key(self,s):
        return TENANT,PRINCIPAL,ROLE,s['topic']

    def probe(self,s):
        key=self.key(s)
        e=self.entries.get(key)
        if not e or s['now']>=e.expires:
            self.entries.pop(key,None)
            return dict(cache='Expired' if e else 'Miss',branch='retrieve',reason='Fresh retrieval')
        # TTL-only is an intentionally unsafe comparison, confined to the simulator.
        return dict(cache='Hit',branch='validate' if self.guard else 'release',
                    reason='Unexpired entry')

    def validate(self,s):
        key=self.key(s)
        e=self.entries[key]
        if not self.store.permitted(PRINCIPAL,e.source):
            self.entries.pop(key)
            return dict(branch='withhold',reason='Access unverified' if not self.store.available
                        else 'Source unavailable' if e.source not in self.store.docs else 'Access denied')
        if self.store.docs[e.source]['revision']!=e.revision:
            self.entries.pop(key)
            return dict(branch='retrieve',reason='Revision changed')
        return dict(branch='release',reason='Access and version valid')

    def retrieve(self,s):
        docs=[d for d in self.store.docs.values() if self.store.permitted(PRINCIPAL,d['id'])]
        source=compare(s['topic'],3,True,docs)['source']
        if not source:
            return dict(branch='withhold',reason='No accessible source')
        d=self.store.docs[source]
        self.entries[self.key(s)]=Entry(source,d['revision'],d['body'],s['now']+TTL)
        return dict(branch='release')

    def release(self,s):
        e=self.entries[self.key(s)]
        if self.guard:
            if (not self.store.permitted(PRINCIPAL,e.source) or
                self.store.docs[e.source]['revision']!=e.revision):
                self.entries.pop(self.key(s),None)
                return self.withhold(s)
        return dict(result='Returned',source=e.source,revision=e.revision,text=e.text)

    def withhold(self,s):
        return dict(result='Withheld',source='',revision=0,text='')

    def ask(self,topic,now):
        return self.graph.invoke(dict(topic=topic,now=now))

def replay(topic,mode):
    if topic not in TOPICS or mode not in MODES:
        raise ValueError('Unknown selection')
    store=Store()
    apps={k:Copilot(store,k=='checked') for k in ('ttl','checked')}
    first=[a.ask(topic,0) for a in apps.values()]
    if not first[0]['source'] or first[0]['source']!=first[1]['source']:
        raise RuntimeError('No common starting source')
    source=first[0]['source']
    store.event(mode,source)
    now=TTL if mode=='expired' else 90
    return store,first,{k:a.ask(topic,now) for k,a in apps.items()}

def run(topic='split',mode='revoked'):
    store,first,second=replay(topic,mode)
    # Expose only experiment measurements. Never serialize the baseline answer.
    def receipt(s):
        ok=s['result']=='Withheld' or (store.permitted(PRINCIPAL,s['source']) and
            store.docs[s['source']]['revision']==s['revision'])
        return {k:s[k] for k in ('cache','result','reason','revision')} | {'valid':ok}
    return dict(topic=topic,question=QUESTIONS[topic][0],mode=mode,event=MODES[mode],
                lifetime=TTL,elapsed=second['ttl']['now'],initial=first[0]['result'],
                **{k:receipt(s) for k,s in second.items()})

def evaluate():
    trials=[run(t,m) for m in MODES for t in TOPICS]
    return dict(trials=trials,questions={t:QUESTIONS[t][0] for t in TOPICS},modes=MODES)

if __name__=='__main__':
    report=evaluate()
    (BASE/'results.json').write_text(json.dumps(report,indent=2))
    for m in MODES:
        rows=[s for s in report['trials'] if s['mode']==m]
        print(m,[(k,sum(s[k]['valid'] for s in rows),rows[0][k]['result']) for k in ('ttl','checked')])
