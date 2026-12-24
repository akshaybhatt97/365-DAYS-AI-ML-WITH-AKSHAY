import json, webbrowser, os
from urllib.parse import parse_qs,urlsplit
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from corrective import run

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url=urlsplit(self.path)
        if url.path=='/':
            data=Path(__file__).with_name('index.html').read_bytes()
            mime='text/html'
        elif url.path=='/run':
            q=parse_qs(url.query)
            try:
                result=run(q.get('case',['P006'])[0],q.get('scenario',['expired'])[0])
            except ValueError:
                return self.send_error(400)
            data=json.dumps(result).encode()
            mime='application/json'
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)

if __name__=='__main__':
    with ThreadingHTTPServer(('127.0.0.1',int(os.getenv('PORT',8539))),Handler) as server:
        url=f'http://127.0.0.1:{server.server_port}/'
        print(url,flush=True)
        if not os.getenv('NO_BROWSER'): webbrowser.open(url)
        server.serve_forever()
