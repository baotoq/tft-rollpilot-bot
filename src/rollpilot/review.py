"""An offline post-match contact sheet. No account area, remote fonts or active content."""
from __future__ import annotations

from base64 import b64encode
from dataclasses import asdict
from html import escape
from pathlib import Path

import cv2

from .decision import validate_targets
from .domain import RollPilotError
from .files import write_new
from .vision import VisionProfile, inspect_frame


def review(
    image: str, profile: VisionProfile, targets: list[str],
    release: str, set_name: str, output: Path,
) -> dict:
    meta = profile.metadata
    if (release, set_name) != (meta.release, meta.set):
        raise RollPilotError("baseline_mismatch", "Declared release or set does not match the profile.")
    canonical = validate_targets(targets, (entry.name for entry in meta.catalog)).canonical if targets else ()
    shop, raster, source_hash = inspect_frame(image, profile)
    matched = [s.index for s in shop.slots if s.name in canonical]
    unknown = [s.index for s in shop.slots if s.state == "unknown"]
    report = {
        "format": "rollpilot-review-v1", "sha256": source_hash, "profile_id": meta.profile_id,
        "release": release, "set": set_name, "locale": meta.locale,
        "slots": [asdict(s) for s in shop.slots], "targets": canonical,
        "matched_slots": matched, "unknown_slots": unknown,
    }
    cards = []
    for slot in shop.slots:
        x, y, w, h = slot.box
        ok, encoded = cv2.imencode(".png", raster[y:y+h, x:x+w])
        if not ok:
            raise RollPilotError("output_error", "Cannot render slot.", status=1)
        crop = b64encode(encoded).decode("ascii")
        label = escape(slot.name) if slot.name else ("Empty" if slot.state == "empty" else "Unknown")
        style, status = (
            ("hit", "Target match") if slot.index in matched else
            ("uncertain", "Unresolved") if slot.index in unknown else
            ("other", "Confirmed empty") if slot.state == "empty" else ("other", "Recognized")
        )
        cards.append(f"""<li class="{style}"><span class="slot">SLOT {slot.index:02d}</span>
          <img src="data:image/png;base64,{crop}" alt="Saved crop for slot {slot.index}">
          <div><strong>{label}</strong><span class="status">{status}</span></div>
          <span class="box">x {x} · y {y}<br>{w} × {h} px</span></li>""")
    if len(matched):
        title = f"{len(matched)} target " + ("match" if len(matched) == 1 else "matches")
    elif not canonical:
        title = "Five slots reviewed"
    elif unknown:
        title = "No confirmed target"
    else:
        title = "No matches in five known slots"
    if unknown:
        detail = "Unresolved slots are not evidence that a target was absent."
    else:
        detail = "All five slots are accounted for in this saved frame."
    mode = "SYNTHETIC DEMO" if meta.release == "Synthetic" else "LOCAL PROFILE"
    target_names = escape(", ".join(canonical)) or "Not supplied"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>RollPilot · Post-match review</title><style>
*{{box-sizing:border-box}}body{{margin:0;font:16px/1.5 system-ui,sans-serif;background:#101821;color:#f4f7fa}}
main{{max-width:1216px;margin:auto;padding:32px 36px 38px}}header,footer,.summary,aside{{display:flex;gap:20px;align-items:center;justify-content:space-between}}
header{{padding-bottom:21px;border-bottom:1px solid #2b3949}}header strong{{letter-spacing:-.65px;font-size:23px}}
.logo{{color:#a0f3b4;margin-right:8px}}.mode,.slot,.box,aside,.label,footer{{font:600 12px/1.55 ui-monospace,monospace;letter-spacing:.8px;color:#aebdcb}}
.mode{{padding:6px 12px;border-radius:20px;background:#213b37;color:#b4f7c4}}
.summary{{margin:35px 0 28px}}h1{{font-size:clamp(29px,4vw,44px);line-height:1.14;letter-spacing:-1.55px;margin:6px 0 10px}}
p{{margin:0;color:#becbd8}}.label{{color:#b3c1ce}}.target{{min-width:142px;text-align:right}}
.target b{{display:block;font-size:24px;color:#a0f3b4}}ol{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:14px;padding:0;list-style:none}}
li{{padding:14px;border:1px solid #334253;background:#17232f;border-radius:16px;overflow-wrap:anywhere}}
li.hit{{border-color:#5daf80}}li.uncertain{{border-color:#ac8449}}
img{{display:block;width:100%;height:auto;border-radius:8px;margin:12px 0 14px}}
li strong{{display:block;font-size:21px;letter-spacing:-.5px}}.status{{color:#baccd9;font-size:14px}}
.hit .status,.hit .slot{{color:#a0f3b4}}.uncertain .status,.uncertain .slot{{color:#ffd18f}}
.box{{display:block;margin-top:15px;font-weight:400;letter-spacing:.1px}}
aside{{border-top:1px solid #2b3949;margin-top:30px;padding:18px 0 14px;flex-wrap:wrap}}
footer{{letter-spacing:.1px;font-weight:400;flex-wrap:wrap;color:#a4b4c4}}
@media(max-width:800px){{main{{padding:18px}}.summary{{margin:20px 0;display:block}}.target{{text-align:left;margin-top:12px}}
.target b{{display:inline;font-size:18px;margin-left:8px}}ol{{grid-template-columns:1fr;gap:9px}}li{{display:grid;align-items:center;grid-template-columns:76px 1fr auto;grid-template-rows:auto 1fr;column-gap:14px;padding:10px}}
img{{grid-column:1;grid-row:1/3;margin:0}}.slot{{grid-column:2}}.box{{grid-column:3;grid-row:1/3;margin:0;font-size:11px}}li strong{{font-size:18px}}
aside,footer{{display:block}}aside span,footer span{{display:block;margin:4px 0}}.mode{{font-size:10px}}}}
@media(max-width:368px){{.box{{display:none}}li{{grid-template-columns:64px 1fr}}}}
</style></head><body><main>
<header><strong><span class="logo">◈</span>RollPilot</strong><span class="mode">{mode}</span></header>
<div class="summary"><div><span class="label">POST-MATCH REVIEW · 01 FRAME</span>
<h1>{title}</h1><p>{detail}</p></div><div class="target"><span class="label">TARGETS</span><b>{target_names}</b></div></div>
<ol>{''.join(cards)}</ol>
<aside><span>{escape(meta.profile_id)} · {escape(meta.set)} · {escape(meta.release)}</span>
<span>1280 × 720 · EN</span></aside><footer><span>Only the five slot crops are embedded. No upload or live input.</span>
<span>SHA-256 · {source_hash[:16]}…</span></footer></main></body></html>"""
    try:
        write_new(output, page.encode("utf-8"))
    except OSError as exc:
        raise RollPilotError("output_error", "Use a new report path in a writable directory.", status=1) from exc
    return report
