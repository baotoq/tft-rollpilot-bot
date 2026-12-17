"""Prespecified single-policy Arena v2 evaluation. Accepts no seeds or style overrides."""
from __future__ import annotations

import csv
from dataclasses import asdict
from hashlib import sha256
from html import escape
from io import StringIO
import json
from math import sqrt
from pathlib import Path
from platform import python_version

from . import arena, arena_v2
from .benchmark import EARLY_CUTOFF, Outcome, _trace
from .files import write_new

PROTOCOL = "arena-v2-tempo-holdout-1"
SEEDS = range(930000, 930100)
STYLE = "tempo"


def _binary(count: int, n: int) -> dict:
    # Wilson interval avoids claiming certainty at 0 or n successes.
    p, z = count / n, 1.959963984540054
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    radius = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return {"count": count, "rate": round(p, 6),
            "wilson95": [round(max(0, center - radius), 6), round(min(1, center + radius), 6)]}


def evaluate(version: str) -> tuple[dict, dict[str, bytes]]:
    matches = StringIO(newline="")
    trace = StringIO()
    columns = tuple(Outcome.__dataclass_fields__)
    writer = csv.DictWriter(matches, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    outcomes: list[Outcome] = []
    traces = 0
    for seed in SEEDS:
        replay = arena_v2.simulate(seed=seed, style=STYLE, audit=True)
        pilot = next(row for row in replay["standings"] if row["name"] == replay["focus"])
        eliminated = pilot["eliminated_in"]
        outcome = Outcome("heldout-v2", seed, STYLE, pilot["place"], pilot["place"] <= 4,
                          pilot["place"] == 1, eliminated is not None and eliminated <= EARLY_CUTOFF,
                          eliminated, pilot["vitality"], len(replay["rounds"]), replay["result"])
        outcomes.append(outcome)
        writer.writerow({name: int(value) if type(value) is bool else value for name, value in asdict(outcome).items()})
        for row in _trace(outcome.split, replay):
            trace.write(json.dumps(row, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n")
            traces += 1
    n = len(outcomes)
    protocol = {
        "id": PROTOCOL, "synthetic": True, "frozen": True,
        "rules": arena_v2.RULES, "entropy": arena_v2.ENTROPY, "style": STYLE,
        "seeds": {"first": SEEDS.start, "last": SEEDS.stop - 1, "count": n},
        "target": "Observed wins; not a target or guarantee",
        "definitions": {"wins": "Pilot placed first", "top4": "Pilot placed first through fourth",
                        "avg_place": "Pilot mean rank among eight; lower is better",
                        "early_ko": f"Pilot reached zero vitality by end of round {EARLY_CUTOFF}, inclusive"},
        "limitations": "Fixed fictional policy and rivals, one preset seed window, no retries or tuning. "
                       "Wilson 95% intervals are descriptive and only concern synthetic outcomes. "
                       "These results do not predict TFT performance; zero wins are possible.",
    }
    summary = {
        "protocol": protocol, "matches": n, "trace_rows": traces,
        "metrics": {"wins": _binary(sum(r.win for r in outcomes), n),
                    "top4": _binary(sum(r.top4 for r in outcomes), n),
                    "avg_place": round(sum(r.place for r in outcomes) / n, 6),
                    "early_ko": _binary(sum(r.early_elimination for r in outcomes), n)},
        "provenance": {
            "rollpilot": version, "python": python_version(),
            "v1_policy_sha256": sha256(Path(arena.__file__).read_bytes()).hexdigest(),
            "v2_engine_sha256": sha256(Path(arena_v2.__file__).read_bytes()).hexdigest(),
            "evaluation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        },
    }
    return summary, {
        "evaluation.json": (json.dumps(summary, sort_keys=True, indent=2) + "\n").encode(),
        "matches.csv": matches.getvalue().encode(), "decisions.jsonl": trace.getvalue().encode(),
        "report.html": render(summary).encode("utf-8"),
    }


def render(summary: dict) -> str:
    result = summary["metrics"]
    n = summary["matches"]
    wins, top, ko = (result[key]["count"] for key in ("wins", "top4", "early_ko"))
    lo, hi = result["wins"]["wilson95"]
    seeds = summary["protocol"]["seeds"]
    return f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Arena v2 · Đánh giá</title><style>
:root{{color-scheme:dark}}*{{box-sizing:border-box}}body{{margin:0;background:#0c1322;color:#eff5ff;font:16px/1.6 system-ui,sans-serif}}
main{{margin:24px auto;max-width:760px;padding:0 14px}}section{{background:#17283e;border:1px solid #344866;border-radius:18px;padding:22px}}
small,p{{color:#bbcee3}}h1{{font-size:clamp(29px,7vw,50px);line-height:1.1;margin:6px 0 10px}}strong{{color:#9cf0cb;font-size:26px;display:block}}
header small{{text-transform:uppercase;letter-spacing:.08em;color:#9cf0cb}}.grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}
.stat{{padding:10px;background:#101b2d;border-radius:9px;border:1px solid #334968}}meter{{width:100%;height:24px}}
</style><main><section><header><small>Đánh giá mô phỏng · 100 seed giữ riêng</small><h1>Tempo · Arena v2</h1></header>
<div class="grid"><div class="stat">Về nhất<strong>{wins}/{n}</strong></div><div class="stat">Top 4<strong>{top}/{n}</strong></div>
<div class="stat">Hạng trung bình<strong>{result["avg_place"]:.2f}</strong></div><div class="stat">Loại ≤ vòng 6<strong>{ko}/{n}</strong></div></div>
<p>Tỷ lệ về nhất quan sát được: {wins}/{n}. Khoảng Wilson 95%: {lo:.1%}–{hi:.1%}.</p>
<meter aria-label="Tỷ lệ về nhất" min="0" max="{n}" value="{wins}"></meter>
<p>Seed {seeds["first"]}–{seeds["last"]}. Chính sách và tập seed giữ riêng được cố định trước. Không chỉnh sau khi xem kết quả.</p>
<p>Chỉ chạy trong Arena hư cấu. Không phải hiệu năng hay tỷ lệ thắng TFT. Có thể không thắng trận nào.</p>
<small>{escape(summary["protocol"]["id"])} · {escape(summary["provenance"]["rollpilot"])}</small></section></main></html>'''


def export(destination: Path, version: str) -> dict:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Evaluation directory already exists.")
    if not destination.parent.is_dir():
        raise FileNotFoundError("Evaluation output needs an existing parent.")
    summary, artifacts = evaluate(version)
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, data in artifacts.items():
        write_new(destination / name, data)
    checks = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(artifacts.items()))
    write_new(destination / "SHA256SUMS.txt", checks.encode("ascii"))
    return summary
