"""Ephemeral loopback gateways. No request bodies, tokens or URLs in logs."""
import http.client
import http.server
import ipaddress
import json
import re
import secrets
import select
import socket
import threading
from pathlib import Path


def public_address(addr):
    ip = ipaddress.ip_address(addr)
    return ip.version == 4 and ip.is_global and not ip.is_multicast and not ip.is_reserved


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(60)


class HTTPS(Handler):
    # Don't buffer the first bytes of a CONNECT tunnel.
    rbufsize = 0

    def do_CONNECT(self):
        match = re.fullmatch(r'([a-zA-Z0-9.-]+):443', self.path)
        if not match or '.' not in match[1] or match[1].lower().endswith(('.local', '.localhost')):
            return self.send_error(403)
        try:
            # Resolve once and connect to the validated numeric IPv4 address.
            answers = socket.getaddrinfo(match[1].rstrip('.')+'.', 443, socket.AF_INET, socket.SOCK_STREAM)
            if not answers or not all(public_address(a[4][0]) for a in answers):
                return self.send_error(403)
            with socket.socket() as remote:
                remote.settimeout(15)
                remote.connect(answers[0][4])
                self.send_response(200, 'Connection established')
                self.end_headers()
                while True:
                    ready, _, _ = select.select([remote, self.connection], [], [], 120)
                    if not ready:
                        return
                    for src in ready:
                        data = src.recv(65536)
                        if not data:
                            return
                        (self.connection if src is remote else remote).sendall(data)
        except OSError:
            self.close_connection = True


class Inference(Handler):
    def do_POST(self):
        if self.path != '/v1/chat/completions' or not secrets.compare_digest(
                self.headers.get('Authorization', ''), 'Bearer '+self.server.token):
            return self.send_error(403)
        try:
            n = int(self.headers.get('Content-Length', 0))
            if not 0 < n <= 16000000:
                return self.send_error(413)
            raw = self.rfile.read(n)
            body = json.loads(raw)
            if body['model'] not in ('muse', 'qwen4') or body.get('stream') is not True:
                return self.send_error(403)
            if any(not isinstance(m.get('content'), (str, type(None))) and
                   not all(p.get('type') == 'text' for p in m['content']) for m in body['messages']):
                return self.send_error(403, 'Text only')
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.send_error(400)
        upstream = http.client.HTTPConnection('127.0.0.1', 8000, timeout=1800)
        try:
            upstream.request('POST', self.path, raw, {'Content-Type':'application/json',
                             'Authorization':'Bearer '+self.server.key})
            res = upstream.getresponse()
            if res.status != 200:
                return self.send_error(502, 'Check local oMLX')
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            for line in res:
                self.wfile.write(line)
        except OSError:
            self.close_connection = True
        finally:
            upstream.close()


def start(stack, handler):
    server = stack.enter_context(http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler))
    if handler is Inference:
        server.token = secrets.token_hex(24)
        server.key = json.loads((Path.home()/'.omlx/settings.json').read_text())['auth']['api_key']
    threading.Thread(target=server.serve_forever, daemon=True).start()
    stack.callback(server.shutdown)
    return server
