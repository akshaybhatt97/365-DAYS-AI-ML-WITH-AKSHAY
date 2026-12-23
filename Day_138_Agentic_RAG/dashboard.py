"""Local dashboard for payment investigations and RAG experiments."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen
from payment_tools import CASES
from guardrails import run_lab
from redteam import run_redteam
from provenance_eval import run_provenance_eval
from eval_harness import run_harness
from trace_experiment import run_trace, SCENARIOS

ROOT = Path(__file__).resolve().parent
MODEL = os.environ.get('PAYMENT_AGENT_MODEL', 'qwen3:4b-instruct')
RUN_LOCK = threading.Lock()


def parse_result(stdout):
    decoder = json.JSONDecoder()
    for i in range(len(stdout)):
        if stdout[i] != '{' or (i and stdout[i-1] != '\n'):
            continue
        try:
            obj, end = decoder.raw_decode(stdout[i:])
        except ValueError:
            continue
        if isinstance(obj, dict) and {'trace', 'evidence', 'decision'} <= obj.keys() and not stdout[i+end:].strip():
            return obj
    raise ValueError('No final investigation JSON in process output.')


def run_case(case, mode):
    if case not in CASES or mode not in {'live', 'fixture'}:
        raise ValueError('Invalid case or execution mode')
    cmd = [sys.executable, '-u', str(ROOT/'demo.py'), case]
    if mode == 'live':
        cmd += ['--live', '--mcp', '--model', MODEL]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or 'Investigation process failed')[-6000:])
    data = parse_result(result.stdout)
    data['mode'] = mode
    data['model'] = MODEL if mode == 'live' else None
    data['mcp_logs'] = [line for line in (result.stdout+'\n'+result.stderr).splitlines() if line.startswith('MCP tools/')]
    data['guardrail_events'] = [json.loads(line[len('GUARDRAIL '):]) for line in result.stderr.splitlines() if line.startswith('GUARDRAIL ')]
    data['system_logs'] = result.stderr[-20000:]
    return data


def model_status():
    try:
        with urlopen('http://127.0.0.1:11434/api/tags', timeout=3) as r:
            models = [m.get('name') for m in json.load(r).get('models', [])]
        return {'online': True, 'installed': MODEL in models, 'model': MODEL, 'models': models}
    except Exception:
        return {'online': False, 'installed': False, 'model': MODEL, 'models': []}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def reply(self, status, body, content_type='application/json; charset=utf-8'):
        raw = body if isinstance(body, bytes) else json.dumps(body, default=str).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        if self.path.split('?')[0] == '/':
            from rag_view import render
            return self.reply(200, render(self.path.partition('?')[2]), 'text/html; charset=utf-8')
        if self.path.split('?')[0] == '/router':
            from select_view import render
            return self.reply(200, render(self.path.partition('?')[2]), 'text/html; charset=utf-8')
        if self.path.split('?')[0] == '/tickets':
            from ticket_view import render
            return self.reply(200, render(self.path.partition('?')[2]), 'text/html; charset=utf-8')
        if self.path.split('?')[0] == '/retries':
            from retry_view import render
            return self.reply(200, render(self.path.partition('?')[2]), 'text/html; charset=utf-8')
        if self.path.split('?')[0] == '/breaker':
            from panel import panel
            return self.reply(200, panel(self.path.partition('?')[2]), 'text/html; charset=utf-8')
        if self.path == '/traces':
            return self.reply(200, (ROOT/'dashboard.html').read_bytes(), 'text/html; charset=utf-8')
        if self.path == '/classic': return self.reply(200, (ROOT/'classic.html').read_bytes(), 'text/html; charset=utf-8')
        if self.path == '/api/guardrails': return self.reply(200, run_lab())
        if self.path == '/api/redteam': return self.reply(200, run_redteam())
        if self.path == '/api/provenance': return self.reply(200, run_provenance_eval())
        if self.path == '/api/evals': return self.reply(200, run_harness())
        if self.path == '/api/status': return self.reply(200, model_status())
        return self.reply(404, {'error': 'Not found'})
    def do_POST(self):
        if self.path == "/rag-live":
            if self.headers.get("Origin") not in (f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"):
                return self.reply(403, {"error":"Local only"})
            from rag_view import render
            if not RUN_LOCK.acquire(False): return self.reply(409, {"error":"Busy"})
            try:
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<512: return self.reply(400,{"error":"Invalid length"})
                return self.reply(200,render(self.rfile.read(n).decode(),True),"text/html; charset=utf-8")
            finally: RUN_LOCK.release()
        if self.path not in {'/api/run','/api/trace'}: return self.reply(404, {'error': 'Not found'})
        if self.headers.get('Origin') not in (None, f'http://127.0.0.1:{self.server.server_port}', f'http://localhost:{self.server.server_port}'):
            return self.reply(403, {'error':'Local dashboard requests only'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 2048: raise ValueError('Invalid request size')
            req = json.loads(self.rfile.read(size))
            if not isinstance(req,dict): raise ValueError('Invalid request')
            if self.path=='/api/trace':
                if req.get('scenario') not in SCENARIOS: raise ValueError('Invalid scenario')
            elif req.get('case') not in CASES or req.get('mode') not in {'live','fixture'}: raise ValueError('Invalid case or mode')
        except (ValueError, TypeError): return self.reply(400, {'error': 'Invalid request'})
        if not RUN_LOCK.acquire(blocking=False): return self.reply(409, {'error':'Another investigation is running'})
        try:
            result = run_trace(req['scenario']) if self.path=='/api/trace' else run_case(req['case'], req['mode'])
            self.reply(200, result)
        except Exception as exc:
            self.reply(500, {'error':str(exc)})
        finally:
            RUN_LOCK.release()


if __name__ == '__main__':
    port = int(os.environ.get('DASHBOARD_PORT','8501'))
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'Payment Investigation Copilot: http://127.0.0.1:{port}', flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
