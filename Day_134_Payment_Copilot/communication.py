"""Custom local agent messaging demo, NOT an implementation of the A2A standard.
HTTP is real; the default worker backend is deterministic for offline tests.
No authentication: localhost only, synthetic records, no money movement.
"""
import json, threading
from contextlib import contextmanager, ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen
from uuid import uuid4
from payment_tools import CASES, read_evidence, safety_gate
from guardrails import ToolPolicy, valid_evidence, emit
from telemetry import server_span, client_request, record_response

SKILLS = {'risk': ['risk'], 'settlement': ['ledger', 'settlement'], 'dispute': ['dispute']}

def fixture_worker(role, case_id):
    policy = ToolPolicy(role, case_id, read_evidence)
    return {k: policy.execute(k, case_id, {}) for k in SKILLS[role]}, 'Offline fixture backend'

@contextmanager
def specialist_service(role, worker=fixture_worker, fault=None, case_scope=None):
    # Each specialist owns its HTTP endpoint and response cache.
    cache, lock = {}, threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def reply(self, status, body):
            data = json.dumps(body).encode()
            record_response(self,status)
            self.send_response(status); self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
        @server_span(role+"-specialist","GET /card")
        def do_GET(self):
            if self.path != '/card': return self.reply(404, {'error':'not found'})
            self.reply(200, {'name':role, 'skills':SKILLS[role], 'transport':'custom-http-json'})
        @server_span(role+"-specialist","POST /tasks")
        def do_POST(self):
            if self.path != '/tasks': return self.reply(404, {'error':'not found'})
            try:
                n = int(self.headers.get('Content-Length', '0'))
                if not 0 < n <= 8192: raise ValueError('invalid length')
                msg = json.loads(self.rfile.read(n))
                if set(msg) != {'task_id','case_id','sender','recipient'}: raise ValueError('invalid fields')
                if msg['sender'] != 'supervisor' or msg['recipient'] != role or msg['case_id'] not in CASES: raise ValueError('invalid routing')
                if not isinstance(msg['task_id'],str) or not 1 <= len(msg['task_id']) <= 100: raise ValueError('invalid task ID')
            except (ValueError, TypeError, KeyError): return self.reply(400, {'error':'invalid task'})
            if case_scope is not None and msg['case_id'] != case_scope:
                emit({'role':role,'case_id':case_scope,'tool':'delegate','status':'BLOCKED','reason':'Case scope mismatch at HTTP boundary'})
                return self.reply(403, {'error':'case outside investigation scope'})
            with lock:
                if msg['task_id'] in cache:
                    original, result = cache[msg['task_id']]
                    if original != msg: return self.reply(409, {'error':'task ID reused with different request'})
                    return self.reply(200, result)
                if fault == 'unavailable': return self.reply(503, {'error':'unavailable'})
                try:
                    evidence, report = worker(role, msg['case_id'])
                    result = {'task_id':msg['task_id'], 'case_id':msg['case_id'], 'sender':role, 'recipient':'supervisor', 'status':'completed', 'evidence':evidence, 'report':report}
                    if fault == 'wrong_case': result['case_id'] = 'P006' if msg['case_id'] != 'P006' else 'P001'
                    if fault == 'incomplete': result['evidence'] = {}
                    cache[msg['task_id']] = (msg, result)
                    return self.reply(200, result)
                except Exception: return self.reply(502, {'error':'worker failed'})
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval':0.05}, daemon=True); thread.start()
    try: yield f'http://127.0.0.1:{server.server_port}'
    finally: server.shutdown(); server.server_close(); thread.join()

@contextmanager
def services(worker=fixture_worker, faults=None, case_scope=None):
    with ExitStack() as stack:
        yield {role:stack.enter_context(specialist_service(role,worker,(faults or {}).get(role),case_scope)) for role in SKILLS}

def http_json(url, data=None, timeout=600, service="specialist"):
    req = Request(url, data=None if data is None else json.dumps(data).encode(), headers={'Content-Type':'application/json'})
    with client_request(req,service,"GET /card" if data is None else "POST /tasks",timeout) as response: return json.load(response)

class Investigation:
    def __init__(self, endpoints, case_id):
        if case_id not in CASES: raise ValueError('unknown case')
        self.endpoints, self.case_id = endpoints, case_id
        self.evidence, self.trace, self.reports = {}, [], {}
        self.run_id = uuid4().hex
    def validate_evidence(self, kind, value):
        return valid_evidence(kind, value)

    def supervisor_payload(self, role, evidence, report):
        # Only typed source evidence crosses the model-facing boundary.
        # Never forward free-form specialist report text to the supervisor.
        return json.dumps({'specialist': role, 'evidence': evidence}, sort_keys=True)

    def delegate(self, role):
        if role in self.reports: return self.reports[role]
        msg = {'task_id':f'{self.run_id}:{role}', 'case_id':self.case_id, 'sender':'supervisor','recipient':role}
        try:
            card = http_json(self.endpoints[role]+'/card',service=role+'-specialist')
            if card['name'] != role or set(card['skills']) != set(SKILLS[role]): raise ValueError('invalid discovery card')
            self.trace.append({'event':'discover', 'agent':role, 'skills':card['skills']})
            self.trace.append({'event':'send_task', **msg})
            result = http_json(self.endpoints[role]+'/tasks',msg,service=role+'-specialist')
            if any(result[k]!=v for k,v in {'task_id':msg['task_id'],'case_id':self.case_id,'sender':role,'recipient':'supervisor','status':'completed'}.items()): raise ValueError('correlation mismatch')
            ev = result['evidence']
            if not isinstance(ev,dict) or set(ev)!=set(SKILLS[role]) or not all(self.validate_evidence(k,v) for k,v in ev.items()): raise ValueError('incomplete or unexpected evidence')
            self.evidence.update(ev)
            self.trace.append({'event':'receive_result','task_id':msg['task_id'],'agent':role,'case_id':self.case_id,'evidence_kinds':sorted(ev)})
            self.reports[role] = self.supervisor_payload(role, ev, result['report'])
        except Exception as exc:
            self.trace.append({'event':'reject_or_unavailable','agent':role,'task_id':msg['task_id'],'error':str(exc)})
            self.reports[role] = 'Evidence unavailable or rejected; review required.'
        return self.reports[role]
    def result(self):
        return {'case_id':self.case_id,'trace':self.trace,'evidence':self.evidence,'decision':safety_gate(self.evidence)}

def offline_investigate(endpoints, case_id):
    inv = Investigation(endpoints,case_id)
    for role in SKILLS: inv.delegate(role)
    return inv.result()
