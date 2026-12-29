import json, os, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit
from experiment import BASE, run, evaluate

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        req=urlsplit(self.path)
        kind='application/json'
        if req.path=='/':
            body=(BASE/'index.html').read_bytes()
            kind='text/html'
        elif req.path=='/report':
            body=json.dumps(evaluate()).encode()
        elif req.path=='/run':
            q=parse_qs(req.query)
            try:
                if set(q)-{'topic','mode'}:
                    raise ValueError()
                body=json.dumps(run(q.get('topic',['split'])[0],q.get('mode',['revoked'])[0])).encode()
            except ValueError:
                return self.send_error(400)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(body)

if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT',8543))),Handler) as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print(url,flush=True)
        if not os.getenv('NO_BROWSER'): webbrowser.open(url)
        server.serve_forever()
