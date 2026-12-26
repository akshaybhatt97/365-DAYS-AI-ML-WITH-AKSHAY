"""Temporal retrieval over a controlled family of text PDFs."""
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import re
from typing import TypedDict
from pypdf import PdfReader
from langgraph.graph import StateGraph, START, END

ROOT = Path(__file__).resolve().parent
PAYMENTS = json.loads((ROOT/'payments.json').read_text())
FILES = {'valid':'FEE-02','missing':'MISSING','conflict':'CONFLICT','overlap':'OVERLAP'}
REVIEW_DATE = '2026-12-26'

def parse(name):
    pages = PdfReader(ROOT/'policies'/(name+'.pdf')).pages
    lines = [(i,line.strip()) for i,p in enumerate(pages,1)
             for line in p.extract_text().splitlines() if line.strip()]
    def get(label,pattern):
        values=[(i,t) for i,t in lines if t.startswith(label)]
        if len(values)!=1:
            raise ValueError(('Missing ' if not values else 'Multiple ')+label.lower()+' fields')
        i,t=values[0]
        match=re.fullmatch(label+' ('+pattern+')',t)
        if not match:
            raise ValueError('Unrecognized '+label.lower())
        return match[1], i
    def extract_date(label):
        ds,p=get(label,r'\d{4}-\d{2}-\d{2}')
        return date.fromisoformat(ds).isoformat(),p
    issued,_=extract_date('Published on')
    first,page=extract_date('Effective from')
    last,_=extract_date('Valid through')
    fee,fee_page=get('Processing fee',r'\d+\.\d{2}%')
    if first>last or Decimal(fee[:-1])>100:
        raise ValueError('Invalid range or fee')
    return dict(id=name,published=issued,start=first,end=last,page=page,
                fee=fee,fee_page=fee_page,bps=int(Decimal(fee[:-1])*100))

def ingest(mode):
    docs=[]
    for name in ('FEE-01',FILES[mode]):
        try:
            docs.append(parse(name))
        except ValueError as err:
            return dict(docs=docs,problem=str(err),blocked=name)
    return dict(docs=docs,problem='',blocked='')

INDEX = {mode:ingest(mode) for mode in FILES}

class State(TypedDict,total=False):
    case:str
    mode:str
    payment:dict
    catalog:dict
    chosen:dict
    reason:str
    current:dict
    historical:dict
    status:str

def retrieve(s):
    p=PAYMENTS[s['case']]
    catalog=INDEX[s['mode']]
    matches=[doc for doc in catalog['docs'] if doc['published']<=REVIEW_DATE
             and doc['start']<=p['capture']<=doc['end']]
    reason=catalog['problem']
    if not reason and len(matches)!=1:
        reason='Overlapping effective dates' if matches else 'No applicable policy'
    return dict(payment=p,catalog=catalog,reason=reason,chosen={} if reason else matches[0])

def calculate(s):
    p=s['payment']
    def apply(doc):
        fee=(p['gross']*doc['bps']+5000)//10000
        net=p['gross']-fee
        return dict(policy=doc['id'],fee=doc['fee'],net=net,gap=net-p['credit'])
    baseline=max((d for d in s['catalog']['docs'] if d['published']<=REVIEW_DATE),
                 key=lambda d:d['published'])
    return dict(current=apply(baseline),historical=apply(s['chosen']),status='Compared')

def review(s):
    return dict(status='Human review',current={},historical={})

g=StateGraph(State)
for fn in (retrieve,calculate,review):
    g.add_node(fn.__name__,fn)
g.add_edge(START,'retrieve')
g.add_conditional_edges('retrieve',lambda s:'review' if s['reason'] else 'calculate')
g.add_edge('review',END)
g.add_edge('calculate',END)
graph=g.compile()

def run(case='T031',mode='valid'):
    if case not in PAYMENTS or mode not in FILES:
        raise ValueError('Invalid input')
    return graph.invoke(dict(case=case,mode=mode))

if __name__=='__main__':
    results=[run(c,m) for c in PAYMENTS for m in FILES]
    (ROOT/'results.json').write_text(json.dumps(results,indent=2))
    for s in results:
        print(s['case'],s['mode'],s['status'],s['reason'],s['historical'].get('gap'))
