import asyncio
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
from experiment import evaluate, DATA, MODES, ROOT

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        content_type = "application/json"
        if url.path == "/":
            body = (ROOT / "index.html").read_bytes()
            content_type = "text/html"
        elif url.path == "/options":
            body = json.dumps({"modes":MODES,"ids":list(DATA)}).encode()
        elif url.path == "/run":
            query = parse_qs(url.query,keep_blank_values=True)
            if set(query) != {"pid","mode"} or len(query["pid"])!=1 or len(query["mode"])!=1:
                return self.send_error(400)
            if query["pid"][0] not in DATA or query["mode"][0] not in MODES:
                return self.send_error(400)
            body = json.dumps(asyncio.run(evaluate(query["pid"],query["mode"]))["rows"][0]).encode()
        elif url.path == "/report":
            body = json.dumps(asyncio.run(evaluate())).encode()
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type",content_type+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__=="__main__":
    with ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT","8546"))),Handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(url,flush=True)
        if not os.getenv("NO_BROWSER"):
            webbrowser.open(url)
        server.serve_forever()
