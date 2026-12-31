"""Loopback-only chat relay. Keep the oMLX credential out of the Pi process."""
import http.client
import http.server
import json
from pathlib import Path
import secrets
import threading


class Chat(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        relay = self.server
        if self.path != '/v1/chat/completions' or self.headers.get('Authorization') != 'Bearer '+relay.token:
            return self.send_error(403)
        size = int(self.headers.get('Content-Length', 0))
        if not 0 < size < 8_000_000:
            return self.send_error(400)
        raw = self.rfile.read(size)
        data = json.loads(raw)
        if data['model'] != 'muse' or relay.calls >= 12:
            return self.send_error(403)
        relay.calls += 1
        row = {k:data.get(k) for k in ['model','max_tokens','reasoning_effort','chat_template_kwargs']}
        row['guide'] = any('pi-help' in str(m['content']) for m in data['messages'] if m['role']=='system')
        conn = http.client.HTTPConnection('127.0.0.1',8000,timeout=180)
        try:
            conn.request('POST',self.path,raw,{'Content-Type':'application/json','Authorization':'Bearer '+relay.key})
            response = conn.getresponse()
            row['status'] = response.status
            if response.status != 200:
                return self.send_error(502)
            self.send_response(200)
            self.send_header('Content-Type','text/event-stream')
            self.end_headers()
            for line in response:
                self.wfile.write(line)
                if line.startswith(b'data: ') and not line.startswith(b'data: [DONE]'):
                    part = json.loads(line[6:])
                    if part.get('usage'):
                        row['usage'] = part['usage']
                    for choice in part.get('choices',[]):
                        if choice.get('finish_reason'):
                            row['finish'] = choice['finish_reason']
        finally:
            conn.close()
            print(json.dumps(row),flush=True)


def start(agent):
    relay = http.server.ThreadingHTTPServer(('127.0.0.1',0),Chat)
    relay.token = secrets.token_hex(24)
    relay.calls = 0
    home = Path.home()
    relay.key = json.loads((home/'.omlx/settings.json').read_text())['auth']['api_key']
    source = json.loads((home/'.pi/agent/models.json').read_text())['providers']['omlx']
    provider = dict(api=source['api'],baseUrl=f'http://127.0.0.1:{relay.server_port}/v1',
                    apiKey=relay.token,models=[m for m in source['models'] if m['id']=='muse'])
    (agent/'models.json').write_text(json.dumps(dict(providers=dict(omlx=provider))))
    threading.Thread(target=relay.serve_forever,daemon=True).start()
    return relay
