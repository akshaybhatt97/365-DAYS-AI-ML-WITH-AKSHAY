"""Observe actual fixture HTTP spans, including deliberately slow/faulty references."""
import json
import argparse
from pathlib import Path
from collections import Counter
from communication import services, Investigation, SKILLS, fixture_worker
from provenance import reference_sources, verify_payment
from payment_tools import CASES
from telemetry import trace_run, span

SCENARIOS={
    'normal': {'title':'Normal settlement','case':'P001'},
    'mismatch': {'title':'Settlement mismatch','case':'P003'},
    'slow_rail': {'title':'Slow payment rail','case':'P001','source_faults':{'settlement':'slow'}},
    'rail_outage': {'title':'Rail unavailable','case':'P001','source_faults':{'settlement':'unavailable'}},
    'risk_outage': {'title':'Risk service unavailable','case':'P001','specialist_faults':{'risk':'unavailable'}},
}

def run_trace(scenario):
    cfg=SCENARIOS[scenario]; case=cfg['case']
    with services(fixture_worker,faults=cfg.get('specialist_faults'),case_scope=case) as endpoints, reference_sources(case,cfg.get('source_faults')) as references:
        with trace_run() as collector:
            with span('payment.investigate','supervisor') as root:
                inv=Investigation(endpoints,case)
                for role in SKILLS:
                    with span('delegate.'+role,'supervisor') as delegation:
                        # Actual application receives or rejects evidence, no model inference.
                        inv.delegate(role)
                        delegation['outcome']='ACCEPTED' if set(SKILLS[role])<=inv.evidence.keys() else 'MISSING_OR_REJECTED'
                        if delegation['outcome']!='ACCEPTED': delegation['status']='ERROR'
                collected=inv.result()
                with span('verify.independent_sources','verifier') as verify:
                    checked=verify_payment(case,collected['evidence'],references)
                    verify['outcome']=checked['provenance']['status']
                with span('decision.route','supervisor') as route:
                    route['outcome']=checked['decision']['status']
                root['outcome']=checked['decision']['status']
            spans=collector.export(); trace_id=collector.trace_id
    root_span=next(s for s in spans if s['parent_span_id'] is None)
    client_spans=[s for s in spans if s['kind']=='client']
    max_client=max(client_spans,key=lambda s:s['duration_ms'])
    summary={'duration_ms':root_span['duration_ms'],'span_count':len(spans),'http_calls':len(client_spans),
             'http_errors':sum(s['status']=='ERROR' for s in client_spans),
             'slowest_service':max_client['service'],'slowest_call_ms':max_client['duration_ms'],
             'decision':checked['decision']['status']}
    return {'scenario':scenario,'title':cfg['title'],'case_id':case,'trace_id':trace_id,
            'mode':'offline_synthetic_http_no_llm','summary':summary,'spans':spans,
            'evidence':collected['evidence'],'decision':checked['decision'],
            'provenance':checked['provenance']}

def run_experiment():
    return {'mode':'offline_synthetic_http_no_llm','results':[run_trace(s) for s in SCENARIOS]}

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--scenario',choices=list(SCENARIOS))
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=run_trace(args.scenario) if args.scenario else run_experiment()
    raw=json.dumps(result,indent=2,ensure_ascii=False)
    if args.output: args.output.write_text(raw+'\n')
    else: print(raw)
