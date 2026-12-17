"""Static Vietnamese benchmark report. No scripts, links, or external resources."""
from __future__ import annotations

from html import escape

LABELS = {"forge": "Forge", "tempo": "Tempo", "expand": "Expand"}
SPLITS = {"tuning": "Tập phát triển", "heldout": "Tập giữ riêng"}
MEASURES = {
    "avg_place": "Hạng TB", "top4": "Top 4", "win": "Hạng nhất", "early_elimination": "Loại ≤ V6",
}
_CSS = """
:root{color-scheme:dark;--bg:#0c1322;--panel:#172439;--line:#334560;--mute:#b4c6dc;
--ink:#edf5ff;--mint:#8cf2cc;--blue:#adcbff;--warn:#ffd7a6}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:22px 18px 32px}.header{background:linear-gradient(128deg,#21385d,#162b42 54%,#143a38);
border:1px solid var(--line);border-radius:18px;padding:22px 24px}.tag{color:var(--mint);letter-spacing:.13em;
font-size:11px;font-weight:750;text-transform:uppercase}.header h1{margin:9px 0 4px;font-size:clamp(29px,6vw,53px);
letter-spacing:-.045em;line-height:1.02}.header p{margin:7px 0 12px;color:var(--mute)}
.chips{display:flex;gap:7px;flex-wrap:wrap}.chip{padding:4px 9px;border:1px solid var(--line);border-radius:7px;background:#102336}
.note{color:var(--mute);font-size:13px;margin:9px 0}.lead{color:var(--mint);font-weight:750}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:13px;margin-top:13px}.panel,.effects{border:1px solid var(--line);
border-radius:13px;background:var(--panel);min-width:0;padding:11px 12px}.panel h2,.effects h2{font-size:20px;margin:0}
.panel p,.effects p{margin:3px 0 8px}.tally,.delta{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:7px 5px;border-bottom:1px solid var(--line);white-space:nowrap}
tr:last-child td{border-bottom:0}th{color:var(--mute);font-size:11px;font-weight:650}td:first-child,th:first-child{text-align:left}
.leader td{color:var(--mint);background:#123630}.box{display:flex;justify-content:flex-end;align-items:center;gap:5px}
meter{width:34px;height:12px;accent-color:var(--blue)}meter::-webkit-meter-optimum-value{background:var(--mint)}
meter::-moz-meter-bar{background:var(--mint)}.effects{margin-top:13px}.delta th:nth-child(2),.delta td:nth-child(2){text-align:center}
.separated{color:var(--mint)}.cover{color:var(--warn)}details{margin-top:7px}summary{cursor:pointer;color:var(--blue)}
.hint{color:var(--mute);font-size:12px;margin-top:13px}a:focus,summary:focus{outline:2px solid var(--mint)}
@media(max-width:760px){main{padding:11px 10px 23px}.header{padding:15px}.panels{grid-template-columns:minmax(0,1fr);gap:9px}
.panel,.effects{padding:9px 8px}.effects{margin-top:9px}th,td{padding:6px 4px}.tally{font-size:13px}}
@media(max-width:390px){meter{display:none}}
"""


def _n(value: object) -> str:
    return escape(str(value), quote=True)


def _panel(name: str, cohort: dict) -> str:
    rows = ""
    for style, sample in cohort["results"].items():
        place = sample["avg_place"]
        rates = "".join(f'<td title="{_n(sample[k]["count"])} trên {_n(cohort["n_pairs"])}">'
                        f'{sample[k]["rate"]:.1%}</td>' for k in ("top4", "win", "early_elimination"))
        rows += (
            f'<tr{" class=leader" if style in cohort["lowest_mean_place"] else ""}>'
            f'<td>{_n(LABELS[style])}</td><td><span class="box">'
            f'<meter aria-label="Hạng trung bình, càng thấp càng tốt" min="1" max="8" low="3" high="6" optimum="1" '
            f'value="{place:.6f}"></meter>{place:.2f}</span></td>{rates}</tr>'
        )
    lo, hi = cohort["seeds"][0], cohort["seeds"][-1]
    return (
        f'<section class="panel"><h2>{_n(SPLITS[name])}</h2>'
        f'<p class="note">{_n(cohort["n_pairs"])} seed · {_n(cohort["n_matches"])} trận · {_n(lo)}–{_n(hi)}</p>'
        '<table class="tally"><thead><tr><th scope="col">Hướng</th><th scope="col">Hạng TB ↓</th>'
        '<th scope="col">Top 4 ↑</th><th scope="col">Hạng nhất ↑</th><th scope="col">Loại ≤ V6 ↓</th>'
        f'</tr></thead><tbody>{rows}</tbody></table></section>'
    )


def _delta_table(cohort: dict, measure: str) -> str:
    rows = ""
    for comparison in cohort["contrasts"]:
        left, right = (LABELS[comparison[field]] for field in ("left", "right"))
        result = comparison["metrics"][measure]
        lo, hi = result["ci95"]
        separated = lo > 0 or hi < 0
        factor, suffix = (1, "") if measure == "avg_place" else (100, " đpt")
        rows += (
            f'<tr><td>{_n(left)} − {_n(right)}</td><td>{result["delta"] * factor:+.2f}{suffix}</td>'
            f'<td class="{"separated" if separated else "cover"}">'
            f'[{lo * factor:+.2f}, {hi * factor:+.2f}]{suffix}</td></tr>'
        )
    return ('<table class="delta"><thead><tr><th scope="col">Cặp (trái − phải)</th><th scope="col">Hiệu</th>'
            f'<th scope="col">Khoảng 95%</th></tr></thead><tbody>{rows}</tbody></table>')


def _conclusion(cohort: dict) -> str:
    leads = cohort["lowest_mean_place"]
    if len(leads) > 1:
        return "Đồng hạng trung bình thấp nhất: " + ", ".join(LABELS[lead] for lead in leads) + "."
    lead = leads[0]
    found, unclear = [], []
    for comparison in cohort["contrasts"]:
        left, right = (comparison[key] for key in ("left", "right"))
        if lead not in (left, right):
            continue
        lo, hi = comparison["metrics"]["avg_place"]["ci95"]
        if lead == left:
            (found if hi < 0 else unclear).append(LABELS[right])
        else:
            (found if lo > 0 else unclear).append(LABELS[left])
    text = f'{LABELS[lead]} có hạng TB thấp nhất ({cohort["results"][lead]["avg_place"]:.2f}).'
    if found:
        text += " Khoảng 95% của chênh lệch không chạm 0 so với " + ", ".join(found) + "."
    if unclear:
        text += " Chưa tách rõ với " + ", ".join(unclear) + " theo khoảng 95%."
    return text


def render_benchmark(summary: dict) -> str:
    cohorts = summary["splits"]
    active = "heldout" if "heldout" in cohorts else "tuning"
    chosen = cohorts[active]
    panels = "".join(_panel(name, cohorts[name]) for name in ("heldout", "tuning") if name in cohorts)
    contrasts = "".join(f'<details><summary>{_n(MEASURES[measure])}</summary>{_delta_table(chosen, measure)}</details>'
                        for measure in MEASURES if measure != "avg_place")
    additional = (
        f'<details><summary>Hạng TB trong tập phát triển</summary>{_delta_table(cohorts["tuning"], "avg_place")}</details>'
        if active == "heldout" and "tuning" in cohorts else ""
    )
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>RollPilot Arena · Benchmark</title><style>{_CSS}</style>
<main><header class="header"><div class="tag">Benchmark ngoại tuyến · Mô phỏng hư cấu</div>
<h1>RollPilot Arena</h1><p>So sánh ba hướng trong cùng tập seed. Đây không phải tỷ lệ thắng TFT.</p>
<div class="chips"><span class="chip"><b>{_n(summary["matches"])}</b> trận</span>
<span class="chip"><b>{sum(row["n_pairs"] for row in cohorts.values())}</b> seed ghép cặp</span>
<span class="chip"><b>{_n(summary["trace_rows"])}</b> bản ghi theo vòng</span></div></header>
<div class="panels">{panels}</div><section class="effects"><h2>Chênh lệch · {_n(SPLITS[active])}</h2>
<p class="lead">{_n(_conclusion(chosen))}</p>{_delta_table(chosen, "avg_place")}
<p class="note">Hạng TB và loại sớm: hiệu âm nghiêng về hướng bên trái. Top 4 và hạng nhất: hiệu dương nghiêng về hướng bên trái.
đpt = điểm phần trăm.</p>{contrasts}{additional}</section>
<footer class="hint">Loại sớm = Pilot hết sinh lực trước hoặc vào cuối vòng {_n(summary["protocol"]["cutoff"])}.
Khoảng 95% bootstrap theo seed, chưa hiệu chỉnh nhiều phép so sánh. Cùng seed khởi đầu không bảo đảm đối thủ diễn biến giống nhau.
Tập giữ riêng không dùng để chỉnh tiếp. {_n(summary["protocol"]["id"])} · {_n(summary["provenance"]["rollpilot"])}.</footer>
</main></html>'''
