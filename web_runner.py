from __future__ import annotations

import json
import urllib.parse
from http.server import BaseHTTPRequestHandler, HTTPServer

from engine import EconomyGame, PlayerChoice


GAME: EconomyGame | None = None
LAST_OUT: dict | None = None

HTML = """
<!doctype html>
<html>
<head>
  <meta charset='utf-8'>
  <title>Economy Prototype</title>
  <style>
    body { font-family: Inter, system-ui, Arial, sans-serif; margin:0; background:#0f172a; color:#e2e8f0; }
    .wrap { display:grid; grid-template-columns: 320px 1fr; min-height:100vh; }
    .left { padding:16px; background:#111827; border-right:1px solid #334155; }
    .right { padding:16px; }
    h1 { margin:0 0 12px 0; font-size:24px; }
    .card { background:#1e293b; border:1px solid #334155; border-radius:10px; padding:12px; margin-bottom:12px; }
    label { display:block; margin:8px 0 4px; font-size:13px; color:#cbd5e1; }
    select,input,button { width:100%; padding:8px; border-radius:8px; border:1px solid #475569; background:#0b1220; color:#f8fafc; }
    button { cursor:pointer; background:#2563eb; border:none; font-weight:600; margin-top:10px; }
    button:hover { background:#1d4ed8; }
    .top { display:grid; grid-template-columns: 1.5fr 1fr; gap:12px; }
    .map { position:relative; height:280px; background:#020617; border:1px solid #334155; border-radius:10px; overflow:hidden; }
    .tile { position:absolute; width:120px; height:80px; border:1px solid #334155; border-radius:10px; background:#0b1220; display:flex; align-items:center; justify-content:center; font-size:12px; }
    .tile:hover { outline:2px solid #38bdf8; }
    .metrics { display:grid; grid-template-columns: repeat(4, minmax(100px,1fr)); gap:8px; }
    .metric { background:#0b1220; border:1px solid #334155; padding:8px; border-radius:8px; }
    .label { font-size:11px; color:#94a3b8; }
    .val { font-size:16px; font-weight:700; }
    pre { white-space:pre-wrap; background:#020617; border:1px solid #334155; border-radius:10px; padding:10px; max-height:340px; overflow:auto; }
  </style>
</head>
<body>
<div class='wrap'>
  <div class='left'>
    <h1>Economy</h1>
    <div class='card'>
      <label>Players</label><input id='players' type='number' min='2' max='6' value='3'>
      <label>Seed</label><input id='seed' type='number' value='7'>
      <button onclick='newGame()'>Start New Game</button>
    </div>

    <div class='card'>
      <div><b>Your Turn (P1)</b></div>
      <label>GDP Wheel</label>
      <select id='wheel'><option>Balanced</option><option>Household</option><option selected>Investment</option><option>State</option><option>External</option></select>
      <label>Demand Stance</label>
      <select id='demand'><option>Austerity</option><option selected>Neutral</option><option>Stimulus</option></select>
      <label>Monetary Stance</label>
      <select id='money'><option>Ease</option><option selected>Hold</option><option>Tighten</option></select>
      <label>Credibility</label>
      <select id='cred'><option selected>Independent</option><option>Politicized</option></select>
      <label>Policy Card</label>
      <select id='policy'><option>R&D Push</option><option>Trade Facilitation</option><option>Fiscal Rule</option><option>Emergency Support</option></select>
      <label>Upgrade System</label>
      <select id='upgrade'><option value=''>None</option><option>Education</option><option>Logistics</option><option>EnergyGrid</option><option>FinancialSystem</option><option>LegalSystem</option><option>SafetyNet</option><option>Innovation</option></select>
      <button onclick='stepTurn()'>Play 1 Turn</button>
    </div>
  </div>

  <div class='right'>
    <div class='top'>
      <div class='card'>
        <div><b>World Map (abstract regions)</b></div>
        <div id='map' class='map'></div>
      </div>
      <div class='card'>
        <div><b>Turn Summary</b></div>
        <div id='turnMeta'>Start a game to begin.</div>
        <div class='metrics' id='p1Metrics'></div>
      </div>
    </div>
    <div class='card'>
      <div><b>Event + Log</b></div>
      <pre id='log'></pre>
    </div>
  </div>
</div>

<script>
let state = null;

function esc(s){return String(s).replace(/[&<>]/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));}

function mapLayout(players){
  const pos = [[20,20],[180,25],[340,30],[80,140],[260,145],[420,150]];
  return players.map((p,i)=>({name:p.name,x:pos[i][0],y:pos[i][1]}));
}

function render(){
  if(!state){return;}
  document.getElementById('turnMeta').innerHTML = `<div>Turn <b>${state.turn}</b></div><div>Event: <b>${esc(state.event)}</b></div><div>Scarce: ${state.scarce_goods.join(', ') || 'None'}</div>`;

  const p1 = state.players.find(p=>p.name==='P1') || state.players[0];
  const metrics = [
    ['Y', p1.Y.toFixed(1)], ['Inflation', (p1.pi*100).toFixed(1)+'%'], ['Debt', (p1.D*100).toFixed(0)+'%'], ['FX', p1.FX.toFixed(1)],
    ['Utilization', (p1.util*100).toFixed(0)+'%'], ['Stability', p1.H.toFixed(2)], ['Institutions', p1.R.toFixed(2)], ['Scarcity S', p1.S.toFixed(3)]
  ];
  document.getElementById('p1Metrics').innerHTML = metrics.map(m=>`<div class='metric'><div class='label'>${m[0]}</div><div class='val'>${m[1]}</div></div>`).join('');

  const map = document.getElementById('map');
  const layout = mapLayout(state.players);
  map.innerHTML = layout.map((r,idx)=>{
      const p = state.players[idx];
      return `<div class='tile' style='left:${r.x}px;top:${r.y}px' onclick='showPlayer(${idx})'>${esc(p.name)}<br>${esc(p.structure)}</div>`;
  }).join('');

  const worldLines = state.goods.map(g=>`${g}: P=${state.prices[g].toFixed(3)} S=${state.market[g].supply_total.toFixed(1)} D=${state.market[g].demand_total.toFixed(1)}`);
  document.getElementById('log').textContent = `Turn ${state.turn}\nEvent: ${state.event}\n\n` + worldLines.join('\n') + `\n\nClick map regions for player dashboards.`;
}

function showPlayer(i){
  const p = state.players[i];
  const short = Object.entries(p.short).map(([k,v])=>`${k}: ${(v*100).toFixed(0)}%`).join(', ');
  const systems = Object.entries(p.systems).map(([k,v])=>`${k}:${v}`).join(' | ');
  document.getElementById('log').textContent =
`Player ${p.name} (${p.structure})
Wheel: ${p.choice.wheel} | Demand: ${p.choice.demand_stance} | Money: ${p.choice.monetary_stance}
Y*: ${p.Y_star.toFixed(2)}  Y: ${p.Y.toFixed(2)}  Util: ${(p.util*100).toFixed(0)}%
C/I/G: ${p.C_real.toFixed(2)} / ${p.I_real.toFixed(2)} / ${p.G_real.toFixed(2)}
NX_fx: ${p.NX_fx.toFixed(2)}
Inflation: ${(p.pi*100).toFixed(2)}%  Debt: ${(p.D*100).toFixed(0)}%  FX: ${p.FX.toFixed(2)}
Stability H: ${p.H.toFixed(2)}  Institutions R: ${p.R.toFixed(2)}  Displacement u: ${p.u.toFixed(3)}
Scarcity S: ${p.S.toFixed(3)}
Shortages: ${short}
Build success: ${p.build_ok}
Systems: ${systems}`;
}

async function newGame(){
  const players = document.getElementById('players').value;
  const seed = document.getElementById('seed').value;
  const r = await fetch(`/new?players=${players}&seed=${seed}`);
  state = await r.json();
  render();
}

async function stepTurn(){
  const body = {
    wheel: document.getElementById('wheel').value,
    demand_stance: document.getElementById('demand').value,
    monetary_stance: document.getElementById('money').value,
    credibility: document.getElementById('cred').value,
    policy_card: document.getElementById('policy').value,
    upgrade_system: document.getElementById('upgrade').value || null
  };
  const r = await fetch('/step', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)});
  state = await r.json();
  render();
}
</script>
</body>
</html>
"""


def to_public(out: dict, game: EconomyGame) -> dict:
    players = []
    for p in out["players"]:
        players.append(
            {
                "name": p["name"],
                "structure": p["structure"],
                "choice": {
                    "wheel": p["choice"].wheel,
                    "demand_stance": p["choice"].demand_stance,
                    "monetary_stance": p["choice"].monetary_stance,
                    "credibility": p["choice"].credibility,
                },
                "Y_star": p["Y_star"],
                "Y": p["Y"],
                "util": p["util"],
                "C_real": p["C_real"],
                "I_real": p["I_real"],
                "G_real": p["G_real"],
                "NX_fx": p["NX_fx"],
                "short": p["short"],
                "S": p["S"],
                "pi": p["pi"],
                "D": p["D"],
                "FX": p["FX"],
                "u": p["u"],
                "H": p["H"],
                "R": p["R"],
                "systems": p["systems"],
                "build_ok": p["build_ok"],
            }
        )
    return {
        "turn": out["turn"],
        "event": out["event"],
        "goods": list(game.world.P.keys()),
        "prices": dict(game.world.P),
        "market": out["market"],
        "scarce_goods": out["scarce_goods"],
        "players": players,
    }


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, payload: dict, code: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        global GAME, LAST_OUT
        if self.path == "/step":
            if GAME is None:
                self._send_json({"error": "Start a game first via /new"}, code=400)
                return
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode() or "{}")
            player_choice = PlayerChoice(
                wheel=payload.get("wheel", "Balanced"),
                demand_stance=payload.get("demand_stance", "Neutral"),
                monetary_stance=payload.get("monetary_stance", "Hold"),
                credibility=payload.get("credibility", "Independent"),
                policy_card=payload.get("policy_card", "R&D Push"),
                upgrade_system=payload.get("upgrade_system"),
            )
            LAST_OUT = GAME.run_turn(choice_overrides={"P1": player_choice})
            self._send_json(to_public(LAST_OUT, GAME))
            return
        self._send_json({"error": "Not found"}, code=404)

    def do_GET(self):
        global GAME, LAST_OUT
        if self.path.startswith('/new'):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            players = int(query.get('players', ['3'])[0])
            seed = int(query.get('seed', ['7'])[0])
            GAME = EconomyGame(EconomyGame.default_players(max(2, min(6, players))), seed)
            LAST_OUT = GAME.run_turn()
            self._send_json(to_public(LAST_OUT, GAME))
            return
        if self.path == '/state':
            if GAME is None or LAST_OUT is None:
                self._send_json({"error": "No game yet"}, code=404)
                return
            self._send_json(to_public(LAST_OUT, GAME))
            return
        if self.path in ['/', '/index.html']:
            body = HTML.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self._send_json({"error": "Not found"}, code=404)


if __name__ == '__main__':
    server = HTTPServer(('0.0.0.0', 8000), Handler)
    print('Open http://localhost:8000 in Chrome')
    server.serve_forever()
