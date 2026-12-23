from tickets import replay

def render(mode):
    options={'lost':'Lost confirmations','parallel':'Concurrent calls','changed':'Changed payload'}
    if mode not in options:
        mode='lost'
    data=replay(mode)
    tabs=''.join(f'<a class="{"active" if k==mode else ""}" href="/tickets?{k}">{v}</a>' for k,v in options.items())
    cards=''
    for run in data['results']:
        rows=''
        for i,e in enumerate(run['events'],1):
            ref=f"R-{e['ticket']:03}" if e['ticket'] else '—'
            rows+=f"""<tr><td>{i:02}</td><td>{ref}</td><td>{e['outcome']}</td><td class="{e['response']}">{e['response']}</td></tr>"""
        cards+=f"""<section><h2>{run['policy']}</h2><strong>{run['tickets']}</strong> tickets stored
        <table><thead><tr><th>Call</th><th>Ticket ID</th><th>Server</th><th>Response</th></tr></thead><tbody>{rows}</tbody></table></section>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Review tickets · Payment Copilot</title><style>
*{{box-sizing:border-box}}body{{margin:0;color:#152940;background:#f3f6fa;font:15px/1.5 system-ui}}nav{{background:#152940;color:white}}main,header{{width:min(1120px,94%);margin:auto}}header,aside{{display:flex;align-items:center;flex-wrap:wrap;gap:18px;padding:20px 0}}header b{{margin-right:auto}}a{{text-decoration:none;color:inherit}}h1{{font-size:35px;letter-spacing:-1px;margin:40px 0 2px}}small,th{{font-size:14px;color:#566d82}}aside a{{padding:10px 15px;border-radius:9px}}.active{{background:#d9eee9;color:#096653}}aside a:last-child{{margin-left:auto;background:#153550;color:white}}article{{display:grid;grid-template-columns:1fr 1fr;gap:18px}}section{{background:white;border:1px solid #dce4ee;padding:25px;border-radius:16px;overflow:auto}}strong{{font-size:48px;vertical-align:middle;margin-right:6px}}h2{{font-size:19px;margin:0}}section:last-child strong,.Received{{color:#087364}}.Lost,.Rejected{{color:#b34326}}table{{width:100%;text-align:left;border-collapse:collapse;margin-top:22px;white-space:nowrap}}td,th{{padding:13px 6px;border-bottom:1px solid #ebeff3}}@media(max-width:900px){{article{{grid-template-columns:1fr}}section{{padding:14px}}aside{{gap:4px}}}}
</style><nav><header><b>Payment Copilot</b><a href="/router">Router</a><a href="/retries">Retries</a><a href="/breaker">Circuit breaker</a><a href="/traces">Traces</a><a href="/classic">Investigations</a></header></nav><main>
<h1>Review ticket idempotency</h1><small>Synthetic case {data['case']} · SQLite · {len(data['results'][0]['events'])} calls per policy</small>
<aside>{tabs}<a href="/tickets?{mode}">Run again</a></aside><article>{cards}</article></main></html>""".replace('>1</strong> tickets stored','>1</strong> ticket stored').encode()
