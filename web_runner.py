from __future__ import annotations

import json
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

from engine import EconomyGame


HTML = """
<!doctype html>
<html>
<head><meta charset='utf-8'><title>Economy Prototype</title></head>
<body>
  <h1>Economy prototype (deterministic)</h1>
  <form id='f'>
    Players <input name='players' type='number' min='2' max='6' value='4'/>
    Turns <input name='turns' type='number' min='1' max='100' value='20'/>
    Seed <input name='seed' type='number' value='7'/>
    <button type='submit'>Run</button>
  </form>
  <pre id='out'></pre>
<script>
const f=document.getElementById('f');
f.onsubmit=async (e)=>{e.preventDefault();const q=new URLSearchParams(new FormData(f));
const r=await fetch('/run?'+q.toString());document.getElementById('out').textContent=await r.text();}
</script>
</body></html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/run'):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            players = int(query.get('players', ['4'])[0])
            turns = int(query.get('turns', ['20'])[0])
            seed = int(query.get('seed', ['7'])[0])
            game = EconomyGame(EconomyGame.default_players(max(2, min(6, players))), seed)
            chunks = []
            for _ in range(turns):
                out = game.run_turn()
                from engine import format_turn
                chunks.append(format_turn(out, game))
            body = "\n".join(chunks).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = HTML.encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', 8000), Handler)
    print('Open http://localhost:8000 in Chrome')
    server.serve_forever()
