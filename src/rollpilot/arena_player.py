"""A self-contained, bounded playback of the locally generated fictional Arena replay."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
import json

_CSS = """
:root{color-scheme:dark;--ink:#eff7ff;--soft:#bbcee1;--line:#33475f;--card:#17263b;--mint:#9ff0cd;--blue:#add0ff;--amber:#f5d298}
*{box-sizing:border-box}body{margin:0;background:#0c1322;color:var(--ink);font:15px/1.45 system-ui,sans-serif}
main{max-width:1080px;margin:auto;padding:21px 15px 30px}header{border:1px solid var(--line);border-radius:19px;padding:19px 22px;
background:linear-gradient(125deg,#243b61,#182d40 62%,#183b39)}h1{font-size:clamp(29px,7vw,52px);letter-spacing:-.047em;
margin:6px 0 5px;line-height:1.04}p{margin:5px 0;color:var(--soft)}.tag{font-size:11px;color:var(--mint);
text-transform:uppercase;letter-spacing:.12em;font-weight:750}.control{margin-top:12px;display:flex;flex-wrap:wrap;align-items:center;gap:7px}
button,select{font:inherit;color:var(--ink);background:#112136;border:1px solid #526986;border-radius:8px;padding:7px 10px;cursor:pointer}
button.primary{background:var(--mint);color:#122b23;border-color:var(--mint);font-weight:750;min-width:88px}
button:disabled{opacity:.48;cursor:default}button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--blue);outline-offset:2px}
.seek{display:flex;gap:7px;align-items:center;min-width:105px;flex:1;color:var(--soft)}.seek input{min-width:0;flex:1;accent-color:var(--mint)}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:10px}
.metric,.panel{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:9px 11px}
.metric small,.muted{color:var(--soft);font-size:12px}.metric strong{font-size:20px;display:block;font-variant-numeric:tabular-nums}
.layout{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:10px;margin-top:10px}
h2{font-size:18px;letter-spacing:-.015em;margin:0 0 5px}h3{font-size:15px;margin:9px 0 2px}
.table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{padding:6px 5px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}th{color:var(--soft);font-size:11px}
td:first-child,th:first-child{text-align:left}tr:last-child td{border-bottom:0}.pilot td{background:#163b37;color:#c6f8e3}
#status{font-weight:650;margin-top:7px;min-height:1.5em}.win{color:var(--mint)}.loss{color:var(--amber)}
#draws{margin:5px 0 0;padding-left:20px}#draws li+li{margin-top:5px}#draws li small{display:block;color:var(--soft)}
#crew{color:var(--blue)}#combat{margin:0 0 6px;font-weight:700}footer{color:var(--soft);font-size:12px;margin-top:11px}
@media(max-width:690px){main{padding:11px 10px 22px}header{padding:15px}.layout{grid-template-columns:minmax(0,1fr)}
.metrics{gap:5px}.metric{padding:7px 6px}.metric strong{font-size:16px}.metric small{font-size:10px}
.control{gap:5px}.control button,.control select{padding:6px 7px}.seek{flex-basis:100%}}
"""

_SCRIPT = """(() => {
"use strict";
const el = id => document.getElementById(id);
const replay = JSON.parse(el("replay-data").textContent);
if (replay.synthetic !== true || !Array.isArray(replay.rounds) || !replay.rounds.length) return;
const rounds = replay.rounds, name = replay.focus;
const zones = { forge: "Forge", tempo: "Tempo", expand: "Expand" };
const stance = {"Recover": "Hồi thế trận", "Build capacity": "Mở ô đội", "Find fusions": "Tìm mảnh ghép",
                "Maintain strength": "Củng cố đội", "Bank reserve": "Giữ dự trữ"};
const endings = {"refresh": "Đổi quầy", "refresh_limit": "Hết lượt đổi", "reserve_floor": "Giữ dự trữ", "crew_ready": "Đội đã đủ"};
let index = 0, timer = null;
const text = (target, value) => { el(target).textContent = String(value); };
const add = (parent, tag, value) => {
 const node = document.createElement(tag);
 node.textContent = String(value);
 parent.appendChild(node);
 return node;
};
const buttons = ["play", "prev", "step", "speed", "seek"];
for (const id of buttons) el(id).disabled = false;
el("seek").max = String(rounds.length);
function redraw() {
 const state = rounds[index], end = index === rounds.length - 1;
 const prepared = state.entrants.find(e => e.name === name);
 const fight = state.combats.find(c => c.entrants.includes(name));
 const counts = new Map(replay.standings.map(e => [e.name, {wins: 0, losses: 0}]));
 for (const past of rounds.slice(0, index + 1)) {
  for (const duel of past.combats) {
   counts.get(duel.winner).wins++;
   counts.get(duel.loser).losses++;
  }
 }
 const sorted = end ? replay.standings.map(row => row.name)
   : Object.keys(state.vitality).sort((a, b) => state.vitality[b] - state.vitality[a] || counts.get(b).wins - counts.get(a).wins || a.localeCompare(b));
 const rows = el("table-body");
 rows.replaceChildren();
 for (const who of sorted) {
  const row = document.createElement("tr");
  if (who === name) row.className = "pilot";
  add(row, "td", who);
  add(row, "td", state.vitality[who]);
  add(row, "td", counts.get(who).wins + "/" + counts.get(who).losses);
  add(row, "td", state.vitality[who] ? "Còn đấu" : "Đã loại");
  rows.appendChild(row);
 }
 text("table-description", end ? "Thứ tự chung cuộc." : "Theo sinh lực hiện tại; chưa phải thứ hạng cuối.");
 text("round", state.round + "/" + rounds.length);
 text("vitality", state.vitality[name] + "/75");
 text("shards", prepared ? prepared.economy.close : "—");
 text("power", prepared ? prepared.power : "—");
 text("summary", (stance[prepared?.stance] || "Pilot không còn trong vòng này") + " · " + state.remaining + " đội còn lại");
 const status = end ? "Kết thúc · Về nhất: " + replay.winner : (timer === null ? "Đang dừng" : "Đang phát") + " · Vòng " + state.round;
 text("status", status);
 text("meta", "Seed " + replay.seed + " · " + zones[replay.style] + " · " + replay.rules);
 el("seek").value = String(state.round);
 el("prev").disabled = index === 0;
 el("step").disabled = end;
 text("play", timer !== null ? "Tạm dừng" : (end ? "Phát lại" : "Phát"));
 el("play").setAttribute("aria-pressed", String(timer !== null));
 const combat = el("combat");
 combat.className = fight ? (fight.winner === name ? "win" : "loss") : "muted";
 combat.textContent = fight ? ((fight.winner === name ? "Thắng " + fight.loser : "Thua " + fight.winner) +
  " · " + fight.damage + " sát thương") : (state.bye === name ? "Nghỉ một vòng" : "Không có trận cho Pilot");
 text("crew", prepared ? prepared.crew.map(u => u.name + (u.fused ? " ✦" : "")).join(", ") || "Đội trống" : "—");
 const money = prepared?.economy;
 text("economy", money ?
  money.open + " + " + money.supply + " tiếp tế − " + money.recruit + " tuyển − " + money.expand +
  " mở ô − " + money.refresh + " đổi quầy = " + money.close + " mảnh" : "Không có kinh tế ở vòng này.");
 const draws = el("draws");
 draws.replaceChildren();
 for (const [i, draw] of (prepared?.decision?.draws || []).entries()) {
  const li = add(draws, "li", "Quầy " + (i + 1) + ": " + draw.offers.map(o => o.name).join(", "));
  const recruited = draw.recruited.map(r => r.name + (r.fused ? " ✦" : "")).join(", ");
  add(li, "small", (recruited ? "Chọn " + recruited + " · " : "Không tuyển · ") + (endings[draw.end] || "—"));
 }
}
function stop() {
 if (timer !== null) clearInterval(timer);
 timer = null;
}
function tick() {
 if (index < rounds.length - 1) index++;
 if (index === rounds.length - 1) stop();
 redraw();
}
function start() {
 const speed = Number(el("speed").value);
 timer = setInterval(tick, 1100 / speed);
}
el("play").addEventListener("click", () => {
 if (timer !== null) { stop(); redraw(); return; }
 if (index === rounds.length - 1) index = 0;
 start(); redraw();
});
el("step").addEventListener("click", () => { stop(); tick(); });
el("prev").addEventListener("click", () => { stop(); index = Math.max(0, index - 1); redraw(); });
el("speed").addEventListener("change", () => { if (timer !== null) { stop(); start(); } });
el("seek").addEventListener("input", () => { stop(); index = Number(el("seek").value) - 1; redraw(); });
window.addEventListener("pagehide", stop);
redraw();
})();
"""


def render_player(replay: dict) -> str:
    """Embed only an in-process replay. Escape the data block separately from markup."""
    if replay.get("synthetic") is not True:
        raise ValueError("Player requires an internally generated fictional replay.")
    payload = json.dumps(replay, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    csp_hash = b64encode(sha256(_SCRIPT.encode("utf-8")).digest()).decode("ascii")
    seed = escape(str(replay["seed"]))
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{csp_hash}'; style-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>Arena · Trình phát offline</title><style>{_CSS}</style>
<main><header><div class="tag">Trình phát offline · dữ liệu mô phỏng hư cấu</div>
<h1>RollPilot Arena Monitor</h1><p>Phát lại trận Arena đã chạy xong. Không kết nối hay điều khiển TFT.</p>
<p id="meta">Seed {seed}</p></header><noscript><p>Bật JavaScript cục bộ để dùng nút phát lại. Không cần mạng.</p></noscript>
<div class="control" aria-label="Nút phát lại">
<button id="play" class="primary" type="button" disabled>Phát</button><button id="prev" type="button" disabled>Vòng trước</button>
<button id="step" type="button" disabled>Vòng sau</button>
<label>Tốc độ <select id="speed" disabled><option value="0.5">0.5×</option><option value="1" selected>1×</option>
<option value="2">2×</option><option value="4">4×</option></select></label>
<label class="seek">Vòng <input id="seek" type="range" min="1" max="1" value="1" disabled></label></div>
<p id="status" role="status">Đang mở replay</p><div class="metrics">
<div class="metric"><small>Vòng</small><strong id="round">—</strong></div><div class="metric"><small>Sinh lực</small><strong id="vitality">—</strong></div>
<div class="metric"><small>Mảnh dự trữ</small><strong id="shards">—</strong></div><div class="metric"><small>Sức mạnh</small><strong id="power">—</strong></div></div>
<div class="layout"><section class="panel"><h2>Quyết định của Pilot</h2><p id="summary"></p><p id="combat"></p>
<p id="crew"></p><p id="economy"></p><h3>Quầy và mảnh đã chọn</h3><ol id="draws"></ol></section>
<section class="panel"><h2>Đội còn lại</h2><p id="table-description" class="muted"></p>
<table class="table"><thead><tr><th scope="col">Đội</th><th scope="col">HP</th><th scope="col">T/B</th><th scope="col">Trạng thái</th></tr></thead>
<tbody id="table-body"></tbody></table></section></div>
<footer>HP: sinh lực, T/B: thắng/thua. Replay không yêu cầu mạng, tài khoản, thiết bị hoặc dữ liệu trận thật.</footer></main>
<script type="application/json" id="replay-data">{payload}</script><script>{_SCRIPT}</script></html>'''
