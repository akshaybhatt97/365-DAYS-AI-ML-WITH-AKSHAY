"""Read-only retrieval loop. Offline policy follows links, Ollama chooses its own actions."""
import json, re, os
from urllib.request import Request,urlopen
from pathlib import Path
ROOT=Path(__file__).resolve().parent
QUESTIONS={'compare':'Does the paid settlement match the expected net amount?',
           'status':'What is the settlement status?',
           'cause':'What caused the settlement difference?'}
def load(name):
    return json.loads((ROOT/name).read_text())
def corpus(case,missing=False):
    l=load('ledger_reference.json')[case]
    r=load('rail_reference.json')[case]
    rail=f'RAIL-{case}'
    ledger=f'LED-{case}'
    docs={rail:dict(text=f"Settlement status {r['status']}. Paid credits in paise {r['credits']}. Fee {r['fee']} paise. For gross and refunds see {ledger}.",data=r,link=ledger)}
    if not missing:
        docs[ledger]=dict(text=f"Ledger gross {l['gross']} paise. Refund {l['refund']} paise. Net equals gross minus refund minus fee.",data=l)
    return docs
def search(query,docs):
    if query in docs: return query
    tokens=lambda s:set(re.findall('[a-z0-9]+',s.lower()))
    scores={k:len(tokens(query)&tokens(d['text'])) for k,d in docs.items()}
    return max(scores,key=scores.get) if any(scores.values()) else None

def decide(question,history):
    prompt="""You are a read-only payment research agent. Use only the retrieved evidence. Return JSON with action (search, answer or abstain), query, answer and citations (list of retrieved IDs). Follow the exact linked LED identifier via search when reconciling. Status alone needs only the rail. If sufficient, give a short answer citing both sources when comparing. All money is in paise, divide by 100 for INR. Never invent a cause. Abstain when evidence is exhausted."""
    payload=dict(model=os.getenv('PAYMENT_AGENT_MODEL','qwen3:4b-instruct'),stream=False,format='json',
                 options={'temperature':0},messages=[dict(role='system',content=prompt),dict(role='user',content=json.dumps(dict(question=question,evidence=history)))])
    req=Request('http://127.0.0.1:11434/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urlopen(req,timeout=120) as response:
        return json.loads(json.load(response)['message']['content'])

def run(case='P003',task='compare',missing=False,agent=None):
    docs=corpus(case,missing)
    q=QUESTIONS[task]
    history=[]
    seen={}
    def finish(answer,status='Answered',draft=None):
        return dict(case=case,question=q,steps=history,answer=answer,status=status,draft=draft)
    def stop(reason):
        return finish(reason,'Abstained')
    query=q
    for _ in range(3):
        key=search(query,docs)
        if not key or key in seen:
            history.append(dict(query=query,id=None,text='No new evidence'))
            return stop('No new evidence. Request manual review.')
        seen[key]=docs[key]
        history.append(dict(query=query,id=key,text=docs[key]['text']))
        rail=seen.get('RAIL-'+case)
        ledger=seen.get('LED-'+case)
        if agent:
            choice=agent(q,history)
            if not isinstance(choice,dict): return stop('Invalid model output.')
            action=choice.get('action')
            if action=='search':
                query=choice.get('query')
                if not isinstance(query,str) or not query.strip(): return stop('Invalid search.')
                continue
            if action!='answer': return stop('Model declined to answer or returned an invalid action.')
        elif task!='status' and rail and not ledger:
            query=rail['link']
            continue
        if not rail or (task!='status' and not ledger): return stop('Missing required source.')
        if task=='cause': return stop('The records show amounts but give no reason for a difference.')
        draft=None
        if agent:
            refs=choice.get('citations')
            draft=choice.get('answer')
            if not isinstance(refs,list) or not all(isinstance(x,str) for x in refs) or set(refs)!=set(seen) or not isinstance(draft,str) or not draft.strip():
                return stop('Missing or invalid model citations or answer.')
        r=rail['data']
        if task=='status': return finish('Settlement status: '+r['status'],draft=draft)
        if r['status']!='paid': return stop('Settlement pending. Final comparison unavailable.')
        l=ledger['data']
        expected=l['gross']-l['refund']-r['fee']
        actual=sum(r['credits'])
        money=lambda n:f'₹{n/100:,.2f}'
        return finish(f'Expected {money(expected)} · Credited {money(actual)} · '+('Matched' if actual==expected else f'{money(abs(expected-actual))} '+('short' if actual<expected else 'over')),draft=draft)
    return stop('Search budget exhausted.')

if __name__=='__main__':
    print(json.dumps([run(),run(task='status'),run(task='cause'),run(missing=True),run('P006')],ensure_ascii=False,indent=2))
