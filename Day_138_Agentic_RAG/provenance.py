"""Deterministic source verification outside the LLM/tool boundary.
Two independent *paths to separately stored synthetic reference snapshots*.
Not a real bank/rail connection or cryptographic evidence attestation.
"""
import json, secrets, threading, hmac, time
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen
from payment_tools import CASES, safety_gate
from guardrails import valid_evidence
from telemetry import server_span, client_request, record_response

ROOT = Path(__file__).resolve().parent
SNAPSHOT = 'fixture-v1'  # pinned test snapshot; not a production freshness check
SOURCES = {
    'ledger': ('ledger-system', 'LED', 'ledger_reference.json'),
    'settlement': ('payment-rail', 'RAIL', 'rail_reference.json')
}

@dataclass(frozen=True)
class SourceConnection:
    url: str
    token: str

@contextmanager
def reference_source(kind, case, fault=None):
    source, prefix, filename = SOURCES[kind]
    records = json.loads((ROOT / filename).read_text())
    token = secrets.token_urlsafe(32)
    route = f'/records/{case}'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def reply(self, code, body):
            raw = json.dumps(body).encode()
            record_response(self,code)
            self.send_response(code)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        @server_span(source,"GET /records/:case")
        def do_GET(self):
            if not hmac.compare_digest(self.headers.get('Authorization',''), f'Bearer {token}'):
                return self.reply(401, {'error':'unauthorized'})
            if self.path != route or case not in records:
                return self.reply(404, {'error':'outside source scope'})
            if fault == 'slow': time.sleep(0.25)
            if fault == 'unavailable' or (callable(fault) and fault()):
                return self.reply(503, {'error':'source unavailable'})
            record = {'source':source, 'record_id':f'{prefix}-{case}',
                      'case_id':case, 'snapshot_id':SNAPSHOT, 'data':records[case]}
            if fault == 'wrong_case': record['case_id']='P999'
            if fault == 'old_snapshot': record['snapshot_id']='fixture-v0'
            if fault == 'bad_schema': record['data']={'invalid':'value'}
            return self.reply(200, record)
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.02},daemon=True)
    thread.start()
    try:
        yield SourceConnection(f'http://127.0.0.1:{server.server_port}', token)
    finally:
        server.shutdown(); server.server_close(); thread.join()

@contextmanager
def reference_sources(case, faults=None):
    if case not in CASES: raise ValueError('Unknown case')
    with ExitStack() as stack:
        yield {kind:stack.enter_context(reference_source(kind,case,(faults or {}).get(kind)))
               for kind in SOURCES}

def read_reference(connection, kind, case):
    """Trusted app configuration, not agent-supplied URL, identity or credentials."""
    source, prefix, _ = SOURCES[kind]
    req=Request(connection.url+f'/records/{case}',headers={'Authorization':f'Bearer {connection.token}'})
    with client_request(req,source,"GET /records/:case",2) as resp:
        raw=resp.read(8193)
        if len(raw)>8192: raise ValueError('Reference response exceeds limit')
        record=json.loads(raw)
    if not isinstance(record,dict) or set(record) != {'source','record_id','case_id','snapshot_id','data'}:
        raise ValueError('Invalid source envelope')
    if (record['source'],record['record_id'],record['case_id']) != (source,f'{prefix}-{case}',case):
        raise ValueError('Reference identity mismatch')
    if record['snapshot_id'] != SNAPSHOT: raise ValueError('Unexpected reference snapshot')
    if not valid_evidence(kind,record['data']): raise ValueError('Invalid source data schema')
    return record

def canonical(kind, data):
    result=dict(data)
    if kind=='settlement':
        # Credit order is not significant; each amount and its multiplicity is.
        result['credits']=sorted(result['credits'])
    return result

def verify_payment(case, evidence, connections, breaker=None):
    """Fail closed if either required reference cannot be checked or differs.
    Never silently replace suspicious agent evidence or treat matching reference
    evidence as overriding risk, dispute, or reconciliation review.
    """
    base=safety_gate(evidence)
    candidate=evidence if isinstance(evidence,dict) else {}
    checks=[]
    for kind,(source,_,_) in SOURCES.items():
        row={'kind':kind,'source':source,'status':'UNVERIFIED',
             'agent_data':candidate.get(kind),'reference':None,'reason':''}
        try:
            if kind == 'settlement' and breaker is not None:
                record=breaker.call(read_reference, connections[kind], kind, case)
            else:
                record=read_reference(connections[kind],kind,case)
            row['reference']=record
            if not valid_evidence(kind,candidate.get(kind)):
                row.update(status='UNVERIFIED',reason='Agent evidence absent or invalid')
            elif canonical(kind,candidate[kind]) != canonical(kind,record['data']):
                row.update(status='MISMATCH',reason='Agent evidence differs from independent reference')
            else:
                row.update(status='MATCH',reason='Evidence agrees with pinned reference')
        except Exception as exc:
            # Do not leak connection credentials or arbitrary response text.
            row.update(status='UNVERIFIED',reason='Reference unavailable or invalid ('+type(exc).__name__+')')
        checks.append(row)
    verified=all(row['status']=='MATCH' for row in checks)
    decision=dict(base)
    decision['reasons']=list(base['reasons'])
    for row in checks:
        if row['status']!='MATCH':
            decision['reasons'].append(f"Source {row['kind']}: {row['status']} — {row['reason']}")
    if not verified: decision['status']='REVIEW_REQUIRED'
    return {'decision':decision,'baseline_decision':base,
            'provenance':{'status':'MATCHED' if verified else 'NOT_VERIFIED',
                          'scope':'ledger_and_settlement_only',
                          'reference_mode':'separate_synthetic_http_snapshots',
                          'checks':checks}}

def verified_investigate(endpoints, case, connections):
    from communication import Investigation, SKILLS
    inv=Investigation(endpoints,case)
    for role in SKILLS: inv.delegate(role)
    collected=inv.result()
    result=verify_payment(case,collected['evidence'],connections)
    collected.update(result)
    return collected
