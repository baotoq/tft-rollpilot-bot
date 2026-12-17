"""Static comparison plus an offline, read-only viewer for held-out round pairs."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
from html import escape
import json

_CSS = """
:root{color-scheme:dark;--muted:#b6c9dc;--ink:#edf6ff;--line:#334864;--mint:#8aeac7;--amber:#ffce89;--blue:#a4cbff}
*{box-sizing:border-box}body{margin:0;background:#091320;color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{margin:0 auto;max-width:880px;padding:20px 12px}header,section{background:#132339;border:1px solid var(--line);
border-radius:18px;padding:18px;margin:0 0 12px}header{background:linear-gradient(125deg,#1a3453,#142539 60%,#153a3b)}
.tag{color:var(--mint);font-size:11px;letter-spacing:.12em;font-weight:750;text-transform:uppercase}
h1,h2,h3,p{margin:0}h1{font-size:clamp(30px,6vw,50px);letter-spacing:-.045em;line-height:1.12;margin:5px 0 7px}
h2{font-size:19px;letter-spacing:-.015em}h3{font-size:16px}p,small,li,summary,footer,label{color:var(--muted)}
strong{color:var(--ink)}.a,.b{font-weight:700}.a{color:var(--blue)}.b{color:var(--amber)}.result{color:var(--mint)}
table{width:100%;border-collapse:collapse;margin:8px 0 11px;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:7px 4px;border-bottom:1px solid var(--line)}
th{font-size:13px;color:var(--muted);font-weight:600}td{font-size:17px}
td:first-child,th:first-child{text-align:left;padding-left:0;font-size:14px}tbody tr:first-child td{font-weight:740}
ul{padding-left:18px;margin:6px 0}summary{cursor:pointer;color:var(--blue)}details{margin-top:9px}
.row,.duo{display:flex;align-items:center;gap:8px;margin-top:10px;flex-wrap:wrap}
.row label{display:grid;gap:3px;min-width:0;flex:1;font-size:12px}
select,button{border:1px solid #476682;padding:8px;border-radius:8px;background:#0e1c30;color:var(--ink);font:inherit;
font-size:14px;min-width:0;max-width:100%;min-height:40px;cursor:pointer}button:disabled{opacity:.42;cursor:default}
button:focus-visible,select:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--mint);outline-offset:2px}
input{accent-color:var(--mint);min-width:55px;flex:1;width:100%}#round{font-weight:700;min-width:55px}
.duo{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:stretch}
article{border:1px solid var(--line);border-radius:11px;padding:11px;background:#0b192c;overflow-wrap:anywhere}
article p{font-size:14px;margin-top:4px}article strong{display:block;margin-top:7px}
#event{margin-top:8px;font-size:14px}.note{font-size:13px;margin-top:7px}footer{font-size:12px}
@media(max-width:550px){main{padding:10px 8px}header,section{padding:13px 12px;border-radius:14px}
td{font-size:15px}th,td{padding:7px 2px}td:first-child,th:first-child{font-size:13px}
.row,.duo{gap:5px}article{padding:9px}article p,article strong{font-size:13px}h3{font-size:14px}
select,button{font-size:13px;padding:6px}.row label:first-child{flex:1.2}}
"""

_SCRIPT = """(() => {
"use strict";
const el = id => document.getElementById(id);
const pairs = JSON.parse(el("pairs").textContent);
const label = (node, tag, text) => {
  const part = document.createElement(tag);
  part.textContent = text;
  node.appendChild(part);
};
const endings = {refresh:"đổi quầy", refresh_limit:"hết lượt đổi", reserve_floor:"giữ dự trữ", crew_ready:"đội đã đủ"};
function card(id, title, place, row) {
  const node = el(id);
  node.replaceChildren();
  label(node,"h3",title + " · #" + place);
  if (!row) { label(node,"p",row === null ? "Pilot đã bị loại." : "Trận đã kết thúc."); return; }
  label(node,"strong","HP " + row.hp + " → " + row.after);
  label(node,"p","Sàn " + row.reserve + " · Còn " + row.close + " mảnh");
  label(node,"p","Sức mạnh " + row.power);
  label(node,"p",row.fight);
  if (row.expand) label(node,"p","Mở ô: −" + row.expand);
  for (const [i,draw] of row.draws.entries()) {
    label(node,"strong","Quầy " + (i + 1));
    label(node,"p",draw.offers.join(", "));
    label(node,"p",(draw.bought.length ? "Mua " + draw.bought.join(", ") : "Không mua") + " · " + endings[draw.end]);
  }
}
const filter = el("filter"), seeds = el("seed"), seek = el("seek");
const filters = {all:() => true, cap:p => p.first_cap, action:p => p.first_action,
                 win:p => (p.places[0] === 1) !== (p.places[1] === 1)};
let shown = [], pair, index;
function redraw() {
  const round = index + 1;
  seek.value = String(round);
  el("round").textContent = "Vòng " + round;
  el("prev").disabled = index === 0;
  el("next").disabled = round === Number(seek.max);
  el("event").textContent = pair.first_action ? "Hành động bắt đầu khác từ vòng " + pair.first_action + "."
    : (pair.first_cap ? "Sàn thay đổi, hành động không đổi." : "Không có vòng nào thay đổi sàn.");
  card("base","A · Gốc",pair.places[0],pair.logs[0][index]);
  card("variant","B · Thử",pair.places[1],pair.logs[1][index]);
}
function selectPair() {
  pair = shown[seeds.selectedIndex];
  seek.max = String(Math.max(...pair.logs.map(log => log.length)));
  index = (pair.first_action || pair.first_cap || 1) - 1;
  redraw();
}
function rebuild() {
  shown = pairs.filter(filters[filter.value]);
  seeds.replaceChildren();
  for (const p of shown) seeds.add(new Option(p.seed + " · #" + p.places[0] + " / #" + p.places[1]));
  seeds.selectedIndex = 0;
  selectPair();
}
for (const opt of filter.options) {
  const count = pairs.filter(filters[opt.value]).length;
  opt.textContent += " (" + count + ")";
  opt.disabled = count === 0;
}
filter.value = pairs.some(filters.action) ? "action" : "all";
filter.addEventListener("change",rebuild);
seeds.addEventListener("change",selectPair);
seek.addEventListener("input",() => { index = Number(seek.value) - 1; redraw(); });
el("prev").addEventListener("click",() => { index--; redraw(); });
el("next").addEventListener("click",() => { index++; redraw(); });
rebuild();
el("viewer").hidden = false;
})();"""


def _round(row: dict) -> dict | None:
    p = row["pilot"]
    if p is None:
        return None
    combat = row["combat"]
    fight = "Nghỉ vòng này"
    if combat:
        won = combat["winner"] == p["name"]
        fight = ("Thắng " + combat["loser"] if won else "Thua " + combat["winner"])
    return {
        "hp": p["vitality_before"], "after": row["pilot_vitality_after"],
        "power": p["power"], "reserve": p["decision"]["reserve_target"],
        "expand": p["economy"]["expand"], "close": p["economy"]["close"], "fight": fight,
        "draws": [{"offers": [o["name"] for o in d["offers"]],
                   "bought": [r["name"] + (" ✦" if r["fused"] else "") for r in d["recruited"]],
                   "end": d["end"]} for d in p["decision"]["draws"]],
    }


def _rate(stats: dict) -> str:
    lo, hi = stats["wilson95"]
    return f"{lo:.1%}–{hi:.1%}"


def render(summary: dict, pairs: list[dict]) -> str:
    """Escape data and markup independently; no URLs, external resources or dynamic scripts."""
    ab, protocol = summary["paired"], summary["protocol"]
    a, b = (summary["holdout"][key] for key in ("control", "candidate"))
    compact = [{**p, "logs": [[_round(row) for row in log] for log in p["logs"]]} for p in pairs]
    payload = json.dumps(compact, ensure_ascii=True, separators=(",", ":"))
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    code_hash = b64encode(sha256(_SCRIPT.encode()).digest()).decode("ascii")
    headline = "Giữ bản thử để nghiên cứu tiếp" if ab["keep_candidate"] else "Giữ Tempo gốc"
    p = ab["exact_two_sided_p"]
    sign = f"Kiểm định cặp hai phía: p = {p:.4g}." if p is not None else "Không có cặp lệch thắng để kiểm định."
    rows, intervals = [], []
    for key, label in (("wins", "Về nhất"), ("top4", "Top 4"), ("early_ko", "Loại ≤ vòng 6"),
                       ("avg_place", "Hạng TB")):
        if key == "avg_place":
            av, bv, diff = f'{a[key]:.2f}', f'{b[key]:.2f}', f'{b[key] - a[key]:+.2f}'
        else:
            av, bv = a[key]["count"], b[key]["count"]
            diff = f"{bv - av:+d}" if bv != av else "0"
            intervals.append(f'<li>{label}: A {_rate(a[key])} · B {_rate(b[key])}</li>')
        rows.append(f'<tr><td>{label}</td><td class="a">{av}</td><td class="b">{bv}</td><td>{diff}</td></tr>')
    start, end = protocol["holdout"]
    dev_start, dev_end = protocol["development"]
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{code_hash}'; style-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; form-action 'none'; object-src 'none'">
<title>Tempo A/B · Arena v2</title><style>{_CSS}</style>
<main><header><div class="tag">Arena v2 · A/B offline · {ab["pairs"]} cặp seed</div>
<h1>{headline}</h1>
<p><span class="a">A · Gốc</span> và <span class="b">B · Thử</span> cùng đấu trên {ab["pairs"]} seed mới.
B hạ sàn dự trữ từ {protocol["control"]} xuống {protocol["frozen_cap"]} mảnh khi HP ≤ {protocol["hp_max"]} ở vòng 2–6.</p>
<table aria-label="Kết quả trên seed giữ riêng"><thead><tr><th>Chỉ số</th><th class="a">A · Gốc</th>
<th class="b">B · Thử</th><th>B − A</th></tr></thead><tbody>{"".join(rows)}</tbody></table>
<p><strong class="result">Thêm {ab["wins_gained"]} trận thắng, mất {ab["wins_lost"]}.</strong>
{ab["wins_unchanged"]} cặp không đổi kết quả thắng / không thắng.</p>
<p class="note">Chỉ giữ B nếu thắng nhiều hơn và không tăng số lần bị loại sớm. Đây là mô phỏng hư cấu, không phải kết quả TFT.</p>
<details><summary>Độ bất định và cách chọn</summary>
<p>{sign} Khoảng Wilson 95% cho từng tỷ lệ, không phải cho chênh lệch:</p>
<ul>{"".join(intervals)}</ul>
<p>Chọn sàn trên seed {dev_start}–{dev_end}, cố định trước khi so sánh trên {start}–{end}.
Kết quả quan sát chưa chứng minh lợi thế lâu dài. Hạng TB và số lần bị loại càng thấp càng tốt.</p></details></header>
<section><h2>Quyết định theo vòng</h2><p>Trong {ab["pairs"]} cặp, {ab["cap_changed_seeds"]} cặp đổi sàn,
<strong>{ab["action_changed_seeds"]} cặp đổi hành động</strong>.</p>
<noscript>Để xem từng vòng, bật JavaScript cục bộ hoặc đọc decisions.jsonl.</noscript>
<div id="viewer" hidden><div class="row"><label>Lọc cặp<select id="filter">
<option value="all">Tất cả</option><option value="cap">Đổi sàn</option>
<option value="action">Đổi hành động</option><option value="win">Đổi thắng/thua</option></select></label>
<label>Seed · hạng cuối A / B<select id="seed"></select></label></div>
<div class="row"><span id="round"></span><button id="prev" type="button" aria-label="Vòng trước">←</button>
<input id="seek" type="range" min="1" max="12" aria-label="Chọn vòng">
<button id="next" type="button" aria-label="Vòng tiếp">→</button></div>
<p id="event" role="status"></p><div class="duo"><article id="base"></article><article id="variant"></article></div></div>
<p class="note">✦ Ghép mảnh. Sàn là mức dự trữ mục tiêu. Khi đang chịu áp lực, cả hai bản đã hạ sàn về 0.</p></section>
<footer>{escape(protocol["id"])} · {escape(summary["provenance"]["rollpilot"])} · Chỉ xem lại dữ liệu đã mô phỏng.</footer></main>
<script type="application/json" id="pairs">{payload}</script><script>{_SCRIPT}</script></html>'''
