from routing import evaluate,route
from urllib.parse import parse_qs
from html import escape
CSS='\n*{box-sizing:border-box}body{margin:0;color:#152940;background:#f3f6fa;font:15px/1.5 system-ui}nav{background:#152940;color:white}main,header{width:min(1120px,94%);margin:auto}header,aside{display:flex;align-items:center;flex-wrap:wrap;gap:18px;padding:20px 0}header b{margin-right:auto}a{text-decoration:none;color:inherit}h1{font-size:35px;letter-spacing:-1px;margin:40px 0 2px}small,th{font-size:14px;color:#566d82}aside a{padding:10px 15px;border-radius:9px}.active{background:#d9eee9;color:#096653}aside a:last-child{margin-left:auto;background:#153550;color:white}article{display:grid;grid-template-columns:1fr 1fr;gap:18px}section{background:white;border:1px solid #dce4ee;padding:25px;border-radius:16px;overflow:auto}strong{font-size:48px;vertical-align:middle;margin-right:6px}h2{font-size:19px;margin:0}section:last-child strong,.Received{color:#087364}.Lost,.Rejected{color:#b34326}table{width:100%;text-align:left;border-collapse:collapse;margin-top:22px;white-space:nowrap}td,th{padding:13px 6px;border-bottom:1px solid #ebeff3}@media(max-width:900px){article{grid-template-columns:1fr}section{padding:14px}aside{gap:4px}}\n'
def render(query):
    args=parse_qs(query)
    t=args.get('t',['0.3'])[0]
    choices=['0','0.3','0.5','0.7']
    if t not in choices:
        t='0.3'
    options=''.join(f'<option value="{x}" {"selected" if x==t else ""}>{x}</option>' for x in choices)
    q=args.get('q',['Why did the refund fail?'])[0][:160]
    trial=route(q,float(t))
    sample=escape(str(trial['evidence'] or 'No tool called'))
    cards=''
    for value,title in [(0,'Always choose'),(float(t),'Allow abstention')]:
        r=evaluate(value)
        bars=''.join(f'<div style="width:{r[k]/r["total"]*100}%;background:{c}"></div>' for k,c in [('correct','#087468'),('wrong','#cc5439'),('abstained','#c9d4e1')])
        cards+=f"""<section><h2>{title}</h2><strong>{r['calls']}</strong> calls / 32 questions
        <div class="bar">{bars}</div><b style="color:#087468">{r['correct']} correct</b> &nbsp; <b style="color:#ac392c">{r['wrong']} wrong</b> &nbsp; {r['abstained']} skipped</section>"""
    rows=''
    for item in sorted(r['rows'],key=lambda i: (i['tool'] is None or i['tool']==i['expected'])):
        flag='Skipped' if not item['tool'] else 'Correct' if item['tool']==item['expected'] else 'Wrong'
        rows+=f"""<tr><td>{escape(item['question'])}</td><td>{item['expected']}</td><td>{item['score']:.3f}</td><td>{item['tool'] or '—'}</td><td class="{flag}">{flag}</td></tr>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tool routing</title><style>{CSS}.bar{{display:flex;height:16px;border-radius:6px;overflow:hidden;margin:12px 0}}form{{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}}input,select,button{{padding:12px;font:inherit;border:1px solid #ccd6df;border-radius:8px}}input{{flex:1;min-width:160px}}button{{background:#126e63;color:white;cursor:pointer}}.Wrong{{color:#b33e28}}.Correct{{color:#087468}}section{{margin-bottom:15px}}code{{overflow-wrap:anywhere}}</style>
<nav><header><b>Payment Copilot</b><a href="/tickets">Tickets</a><a href="/traces">Traces</a><a href="/classic">Investigations</a></header></nav>
<main><h1>Selective tool routing</h1><small>TF-IDF · 24 training examples · 32 test questions · Synthetic case P003</small>
<form><input aria-label="Question" name="q" maxlength="160" value="{escape(q)}"><label>Threshold <select name="t">{options}</select></label><button>Run router</button></form>
<article>{cards}</article><section><h2>{escape(q)}</h2><p>{trial['tool'] or 'Abstain'} · Similarity {trial['score']:.3f}</p><code>{sample}</code></section>
<section><h2>Test results</h2><table><tr><th>Question</th><th>Expected</th><th>Similarity</th><th>Tool</th><th>Result</th></tr>{rows}</table></section></main></html>""".encode()
