"""Self-contained HTML for a completed fictional arena run; no scripts or assets."""
from __future__ import annotations

from html import escape

from .arena import START_VITALITY, STYLES

_STANCE = {
    "Recover": "Hồi thế trận", "Build capacity": "Mở ô đội", "Find fusions": "Tìm mảnh ghép",
    "Maintain strength": "Củng cố đội", "Bank reserve": "Giữ dự trữ",
}
_STYLES = {
    "forge": ("Đúc đội", "Ưu tiên ghép các mảnh đang có."),
    "tempo": ("Giữ nhịp", "Đổi dự trữ lấy sức mạnh tức thời."),
    "expand": ("Mở rộng", "Tích trữ để tăng quy mô đội hình."),
}
_CSS = """
:root{color-scheme:dark;--base:#0c1120;--card:#172237;--line:#31415a;--soft:#abc0d5;
--ink:#eff6ff;--mint:#8af0cb;--amber:#ffd090;--blue:#9dc8ff}
*{box-sizing:border-box}body{margin:0;background:var(--base);color:var(--ink);
font:15px/1.5 system-ui,sans-serif}main{max-width:1040px;margin:auto;padding:28px 18px 44px}
.hero{border:1px solid var(--line);border-radius:20px;background:linear-gradient(130deg,#203355,#192740 57%,#153b38);
padding:25px 26px 22px;box-shadow:0 12px 42px #05091877}.hero h1{font-size:clamp(34px,7vw,60px);
line-height:1.02;margin:11px 0 8px;letter-spacing:-.045em}.hero p{margin:5px 0;color:var(--soft)}
.tag{color:var(--mint);font-size:12px;font-weight:750;letter-spacing:.13em;text-transform:uppercase}
.pills,.style-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:9px}
.pills{margin-top:19px}.pill,.style{border:1px solid var(--line);padding:10px 12px;border-radius:11px;background:#101a2bbd}
.pill small,.style small,.sub,.hint,.out{color:var(--soft)}.pill strong{display:block;font-size:20px}
.style-grid{margin:10px 0 0}.style.active{border-color:var(--mint);background:#133832}
.style small{display:block;margin-top:3px;line-height:1.25}.style b{color:var(--mint)}
.layout{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:17px}
h2{font-size:20px;margin:23px 0 3px;letter-spacing:-.02em}.hint{font-size:13px;margin:0 0 10px}
.timeline{display:grid;gap:7px}details{border:1px solid var(--line);border-radius:10px;background:var(--card)}
summary{cursor:pointer;list-style:none;display:grid;grid-template-columns:31px minmax(0,1fr) 74px 46px 16px;
gap:8px;align-items:center;padding:9px 10px}summary::-webkit-details-marker{display:none}
summary:after{content:"+";text-align:center;color:var(--mint)}details[open] summary:after{content:"−"}
summary:focus-visible{outline:2px solid var(--mint);outline-offset:2px}
.num{border-radius:7px;padding:2px 0;background:#243d59;color:var(--blue);text-align:center;
font-weight:780;font-variant-numeric:tabular-nums}.sub{display:block;font-size:12px}
.out{display:block;line-height:1.18}.win{color:var(--mint)}.loss{color:var(--amber)}
.vitality,.wallet{font-size:12px;font-variant-numeric:tabular-nums}
meter{display:block;width:60px;height:9px;accent-color:#78d7b6}
meter::-webkit-meter-optimum-value{background:#78d7b6}meter::-moz-meter-bar{background:#78d7b6}
.detail{padding:0 11px 11px;color:var(--soft);font-size:13px}.detail p{margin:3px 0 5px}
.duels{margin:3px 0 0;padding-left:17px}.duels li+li{margin-top:3px}
.board{width:100%;border:1px solid var(--line);border-radius:10px;overflow:hidden;border-spacing:0;
background:var(--card);font-variant-numeric:tabular-nums}th,td{padding:8px;text-align:left;border-top:1px solid #293751}
th{font-size:12px;color:var(--soft);border-top:0}td:nth-child(n+3),th:nth-child(n+3){text-align:right}
.focus td{background:#163a37;color:#d2f8e8}.noteblock{color:var(--soft);border-top:1px solid var(--line);margin-top:22px;padding-top:11px;font-size:13px}
@media(max-width:680px){main{padding:13px 12px 25px}.hero{padding:17px 16px 15px}
.layout{display:block}.style,.pill{padding:8px}.style small{font-size:11px}.pills,.style-grid{gap:6px}summary{gap:6px}
.pill strong{font-size:18px}}
"""


def _escape(value: object) -> str:
    return escape(str(value), quote=True)


def _round(view: dict, focus: str) -> str:
    detail = next((row for row in view["entrants"] if row["name"] == focus), None)
    duel = next((row for row in view["combats"] if focus in row["entrants"]), None)
    health = view["vitality"][focus]
    if duel:
        win = duel["winner"] == focus
        opponent = duel["loser"] if win else duel["winner"]
        label = f'<span class="{"win" if win else "loss"}">{"Thắng" if win else "Thua"}</span> · {_escape(opponent)}'
    elif detail:
        label = "Nghỉ một vòng"
    else:
        label = "Đã bị loại"
    phase = _STANCE[detail["stance"]] if detail else f'{view["remaining"]} đội còn lại'
    wallet = detail["economy"]["close"] if detail else "—"

    team = ""
    if detail:
        crew = ", ".join(_escape(unit["name"]) + (" ✦" if unit["fused"] else "")
                         for unit in detail["crew"]) or "Trống"
        e = detail["economy"]
        team = (
            f'<p><strong>Đội:</strong> {crew} · Sức mạnh {_escape(detail["power"])}</p>'
            f'<p><strong>Mảnh:</strong> {_escape(e["open"])} + {_escape(e["supply"])} tiếp tế'
            f' − {_escape(e["recruit"])} tuyển − {_escape(e["expand"])} mở ô'
            f' − {_escape(e["refresh"])} đổi quầy = {_escape(e["close"])}</p>'
        )
    duels = "".join(
        f'<li>{_escape(d["winner"])} thắng {_escape(d["loser"])} · {_escape(d["damage"])} sát thương'
        f'{" · Loại" if d["knockout"] else ""}{" · Hòa điểm" if d["tie"] else ""}</li>'
        for d in view["combats"]
    )
    if view["bye"]:
        duels += f'<li>{_escape(view["bye"])} nghỉ vòng.</li>'
    return (
        f'<details><summary><span class="num">{_escape(view["round"]):0>2}</span>'
        f'<span class="out">{label}<small class="sub">{_escape(phase)}</small></span>'
        f'<span class="vitality">{_escape(health)}/{START_VITALITY} HP'
        f'<meter aria-label="Sinh lực" min="0" max="{START_VITALITY}" value="{_escape(health)}"></meter></span>'
        f'<span class="wallet" aria-label="{_escape(wallet)} mảnh">{_escape(wallet)} ◆</span></summary>'
        f'<div class="detail">{team}<ul class="duels">{duels}</ul></div></details>'
    )


def render_arena(replay: dict) -> str:
    focus = replay["focus"]
    focus_place = next(p["place"] for p in replay["standings"] if p["name"] == focus)
    styles = "".join(
        f'<div class="style{" active" if key == replay["style"] else ""}"><b>{_escape(label)}</b>'
        f'<small>{_escape(explainer)}</small></div>' for key, (label, explainer) in _STYLES.items()
    )
    standing = "".join(
        f'<tr{" class=focus" if p["name"] == focus else ""}><td>{_escape(p["place"])}</td>'
        f'<td>{_escape(p["name"])}<small class="sub">{_escape(STYLES[p["style"]].name)}</small></td>'
        f'<td>{_escape(p["wins"])}/{_escape(p["losses"])}</td><td>{_escape(p["vitality"])}</td>'
        f'<td>{_escape(p["eliminated_in"] or "—")}</td></tr>' for p in replay["standings"]
    )
    ending = ("Một đội trụ lại" if replay["result"] == "last-standing"
              else "Hết số vòng: xếp theo sinh lực, sau đó theo thắng và sức mạnh")
    timeline = "".join(_round(view, focus) for view in replay["rounds"])
    return f'''<!doctype html>
<html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>RollPilot Arena · Replay</title><style>{_CSS}</style>
<main><header class="hero">
<div class="tag">Replay ngoại tuyến · Mô phỏng hư cấu</div>
<h1>RollPilot Arena</h1><p>Tám đội tự đấu từ đầu đến cuối. Không kết nối hay điều khiển TFT.</p>
<div class="pills">
<div class="pill"><small>Hạng Pilot</small><strong>#{_escape(focus_place)} / 8</strong></div>
<div class="pill"><small>Số vòng</small><strong>{len(replay["rounds"])}</strong></div>
<div class="pill"><small>Về nhất</small><strong>{_escape(replay["winner"])}</strong></div></div>
</header><div class="style-grid">{styles}</div>
<div class="layout"><section><h2>Diễn biến của Pilot</h2>
<p class="hint">Bấm vào từng vòng để xem đội, kinh tế và các cặp đấu.</p>
<div class="timeline">{timeline}</div></section>
<section><h2>Kết quả cuối</h2><p class="hint">{_escape(ending)}.</p>
<table class="board" aria-label="Bảng xếp hạng"><thead><tr><th scope="col">#</th>
<th scope="col">Đội</th><th scope="col">T/B</th><th scope="col">HP</th><th scope="col">Loại</th>
</tr></thead><tbody>{standing}</tbody></table>
<p class="hint">T/B: thắng/thua · Loại: vòng đội hết sinh lực.</p></section></div>
<footer class="noteblock">Seed {_escape(replay["seed"])} · {_escape(replay["rules"])} ·
Tất cả đội, đơn vị và luật trong replay là hư cấu. Kết quả không dự báo thắng thua trong TFT.</footer>
</main></html>'''
