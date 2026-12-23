from resilience import replay

def panel(scenario):
    choices={'recovery':'Rail recovery','outage':'Ongoing outage','mismatch':'Settlement mismatch'}
    if scenario not in choices:
        scenario='recovery'
    report=replay(scenario)
    base,guard=report['runs']
    tabs=''.join(f'<a class="{"on" if s==scenario else ""}" href="/breaker?{s}">{v}</a>' for s,v in choices.items())
    metrics=''.join(f'<div><small>{label}</small><strong>{n}</strong></div>' for label,n in [
        ('Baseline calls',base['calls']),('Protected calls',guard['calls']),('Calls avoided',base['calls']-guard['calls']),('Reviews with breaker',guard['reviews'])])
    grid='<b>Attempt</b>'+''.join(f'<small>{i}</small>' for i in range(1,13))
    for title,run in [('Baseline',base),('Circuit breaker',guard)]:
        grid+=f'<b>{title}</b>'
        for r in run['rows']:
            code=r['http']
            grid+=f'<span class="c{code}">{code}</span>'
    grid+='<b>State after call</b>'+''.join('<small>'+r['state'].title()+'</small>' for r in guard['rows'])
    rows=''
    for r in guard['rows']:
        action='Recovery probe' if r['probe'] else 'Skipped' if r['http']=='SKIP' else 'Lookup'
        decision='Review required' if r['decision']=='REVIEW_REQUIRED' else 'No issue flagged'
        rows+=f"""<tr><td>{r['attempt']:02}</td><td>{action}</td><td>{r['http']}</td><td>{r['state'].title()}</td><td>{decision}</td></tr>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rail resilience · Payment Copilot</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f4f6f9;color:#172c40;font:15px/1.5 system-ui,sans-serif}}nav{{background:#13283b;color:white}}main,header{{width:min(1140px,94%);margin:auto}}header,.tabs,.top{{display:flex;align-items:center;gap:20px;flex-wrap:wrap}}header{{padding:19px 0}}a{{text-decoration:none;color:inherit}}header a{{color:#c0d1dd}}header b,.top h1{{margin-right:auto}}h1{{font-size:31px;letter-spacing:-1px}}.tabs{{gap:5px}}.tabs a,.run{{padding:10px 16px;border-radius:8px;font-weight:550}}.on{{background:#d6eee9;color:#126357}}.run{{background:#126e63;color:white}}section,.metrics{{background:white;border:1px solid #dfe5ec;border-radius:15px;margin:19px 0;padding:24px;overflow:auto}}.metrics{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}}strong{{display:block;font-size:34px}}small{{font-size:13px;color:#607286}}h2{{margin:0 0 20px;font-size:18px}}.grid{{display:grid;grid-template-columns:135px repeat(12,1fr);gap:7px;align-items:center;text-align:center;min-width:850px}}.grid b{{text-align:left;font-size:14px}}span{{border-radius:7px;font:bold 14px/52px monospace;background:#eef1f6;color:#53657c}}.c503{{background:#ffe4e0;color:#ac3529}}.c200{{background:#d6f3e8;color:#096655}}table{{width:100%;border-collapse:collapse;text-align:left;white-space:nowrap}}td,th{{padding:10px;border-bottom:1px solid #edf0f3}}th{{color:#647589;font-size:13px}}@media(max-width:780px){{.metrics{{grid-template-columns:1fr 1fr}}header,.top{{gap:9px}}h1{{margin-bottom:0}}.tabs a{{padding:7px}}}}
</style><nav><header><b>Payment Copilot</b><a href="/retries">Retries</a><a href="/traces">Trace explorer</a><a href="/classic">Investigations</a>Local sandbox</header></nav>
<main><div class="top"><h1>Payment rail resilience</h1><small>Synthetic · {report['case']}</small><a class="run" href="/breaker?{scenario}">Run again</a></div>
<div class="tabs">{tabs}</div><div class="metrics">{metrics}</div>
<section><h2>Settlement lookups</h2><div class="grid">{grid}</div></section>
<section><h2>Protected verification log</h2><table><thead><tr><th>Attempt</th><th>Operation</th><th>HTTP</th><th>Final state</th><th>Decision</th></tr></thead><tbody>{rows}</tbody></table></section></main></html>""".encode()
