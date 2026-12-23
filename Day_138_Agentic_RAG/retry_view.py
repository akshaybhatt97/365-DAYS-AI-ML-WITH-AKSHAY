from retries import compare

def render(key):
    options={'brief':'100 ms outage','down':'Persistent outage','mismatch':'Settlement mismatch'}
    if key not in options:
        key='brief'
    data=compare(key)
    tabs=''.join(f'<a class="{"active" if k==key else ""}" href="/retries?{k}">{v}</a>' for k,v in options.items())
    rows=''
    scale=max(1,max(r['peak'] for r in data))
    for r,color in zip(data,['#bf593e','#4864bf','#087768']):
        bars=''.join(f'<div title="{i*10}–{i*10+9} ms · {n} retries" style="height:{100*n/scale}%;background:{color}"></div>' for i,n in enumerate(r['bins']))
        rows+=f"""<section><div><b style="color:{color}">{r['policy']}</b><article>{bars}</article></div>
        <strong>{r['peak']}</strong><strong>{r['calls']}</strong><strong>{r['recovered']}</strong><strong>{r['reviews']}</strong></section>"""
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Settlement retries</title>
<style>
body{{margin:0;background:#f3f6fa;color:#15283e;font:15px system-ui}}nav{{background:#13283b;color:white}}header,main{{width:min(1100px,94%);margin:auto}}header,aside,footer{{display:flex;gap:18px;flex-wrap:wrap;align-items:center;padding:20px 0}}header b{{margin-right:auto}}a{{color:inherit;text-decoration:none}}h1{{font-size:34px;margin:35px 0 8px;letter-spacing:-1px}}small,footer{{color:#526981;font-size:14px}}aside a{{padding:10px 15px;border-radius:8px}}.active{{background:#d2efe7;color:#075f54}}aside a:last-child{{background:#17324c;color:white;margin-left:auto}}main>div{{background:white;padding:24px;border-radius:16px;overflow:auto}}section{{display:grid;grid-template-columns:48% repeat(4,13%);align-items:center;text-align:center;padding:18px 0;border-bottom:1px solid #e1e7ed;min-width:735px}}section>*:first-child{{text-align:left}}article{{display:flex;align-items:end;height:68px;gap:3px;border-bottom:1px solid #cfd9e3;background:repeating-linear-gradient(to right,#eff3f7 0 1px,transparent 1px 16.6667%);margin-top:10px}}article div{{flex:1;border-radius:3px 3px 0 0}}strong{{font-size:25px}}footer{{width:48%;justify-content:space-between;min-width:353px;gap:0;padding:10px 0 0}}
</style><nav><header><b>Payment Copilot</b><a href="/tickets">Tickets</a><a href="/breaker">Circuit breaker</a><a href="/traces">Traces</a><a href="/classic">Investigations</a></header></nav>
<main><h1>Settlement retries</h1><small>20 simulated clients · 4 attempts per lookup · Virtual clock</small>
<aside>{tabs}<a href="/retries?{key}">Run again</a></aside><div><section><b>Retries per 10 ms</b><b>Peak</b><b>Calls</b><b>Recovered</b><b>Review</b></section>{rows}<footer><span>0 ms</span><span>120 ms</span><span>240 ms</span><span>360 ms</span></footer></div></main></html>""".encode()
