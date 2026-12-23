from select_view import CSS
from urllib.parse import parse_qs
from html import escape
from rag import run,decide,QUESTIONS
def render(query,live=False):
    params=parse_qs(query)
    task=params.get('task',['compare'])[0]
    if task not in QUESTIONS:task='compare'
    case=params.get('case',['P003'])[0]
    cases=[f'P00{i}' for i in range(1,7)]
    if case not in cases:case='P003'
    missing='missing' in params
    def options(items,chosen):
        return ''.join(f'<option value="{k}" {"selected" if k==chosen else ""}>{v}</option>' for k,v in items.items())
    try:
        r=run(case,task,missing,agent=decide if live else None)
        result=f"""<section><small>{r['status']} · {len(r['steps'])} searches</small><h2>{escape(r['answer'])}</h2></section>"""
        for s in r['steps']:
            result+=f"""<section><small>Search · {escape(s['query'])}</small><h2>{escape(s['id'] or 'No match')}</h2>{escape(s['text'])}</section>"""
        if r['draft']:result+='<section><small>Model draft · Verify against records</small><p>'+escape(r['draft'])+'</p></section>'
    except (OSError,ValueError,KeyError,TypeError):
        result='<section>Live run failed. Check Ollama and qwen3:4b-instruct or retry with the offline policy.</section>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Evidence search</title><style>{CSS}main{{max-width:960px}}form{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:25px 0}}select,button{{font:inherit;padding:10px;border:1px solid #ced8df;border-radius:8px;background:white;max-width:100%}}button{{cursor:pointer}}button:last-child{{background:#126b62;color:white}}section{{margin-bottom:12px;overflow-wrap:anywhere}}section:first-of-type{{background:#ddf4eb;color:#085e53}}h2{{margin:6px 0}}</style>
<nav><header><b>Payment Copilot</b><a href="/router">Tool routing</a><a href="/traces">Traces</a><a href="/classic">Investigations</a></header></nav>
<main><h1>Settlement investigation</h1><small>Synthetic records · {'Live Ollama' if live else 'Offline rule-based replay'} · Read only</small>
<form action="/" method="get"><select name="case" aria-label="Case">{options(dict(zip(cases,cases)),case)}</select><select name="task" aria-label="Question">{options(QUESTIONS,task)}</select><label><input type="checkbox" name="missing" {'checked' if missing else ''}> Hide ledger</label>
<button>Run offline</button><button formaction="/rag-live" formmethod="post">Run Ollama</button></form>{result}</main></html>""".encode()
