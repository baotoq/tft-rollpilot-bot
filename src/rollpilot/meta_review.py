"""Compare a manually transcribed final board with a pinned, offline reference."""
from __future__ import annotations

from html import escape
import json
from pathlib import Path

from .domain import RollPilotError, normalize_name
from .files import digest, read_file, unique_object, write_new

# Use a new filename + digest for each revision. Never infer the patch from a CDN version.
_SNAPSHOTS = {
    (19, "19.2", "en_US"): ("set19-19.2-en_US-20261217.1", "c0320921949443189abd4bf6910bb6930a0b5a3e9d145139bd7eae76cf7e94b2"),
}
_FIELDS = {"status", "set", "patch", "locale", "placement", "board"}


def _name(value: object) -> str:
    if not isinstance(value, str) or not (1 <= len(value.strip()) <= 80) or not value.isprintable():
        raise ValueError("Expected a display name.")
    return normalize_name(value)


def _board(match: dict) -> dict[str, set[str] | None]:
    """Require unique names. An omitted items key means unknown, not an empty loadout."""
    if (not isinstance(match, dict) or match.keys() not in (_FIELDS, _FIELDS | {"example"})
            or type(match.get("example", False)) is not bool or match["status"] != "completed"):
        raise ValueError("Only complete final-board records are supported.")
    if (type(match["set"]) is not int or not isinstance(match["patch"], str)
            or not isinstance(match["locale"], str) or type(match["placement"]) is not int
            or not 1 <= match["placement"] <= 8):
        raise ValueError("Invalid match metadata.")
    if not isinstance(match["board"], list) or not 1 <= len(match["board"]) <= 32:
        raise ValueError("Expected a nonempty final board.")
    board = {}
    for slot in match["board"]:
        if not isinstance(slot, dict) or slot.keys() not in ({"unit"}, {"unit", "items"}):
            raise ValueError("Invalid board entry.")
        name = _name(slot["unit"])
        if name in board:
            raise ValueError("One entry per distinct champion is required.")
        items = slot.get("items", [])
        if not isinstance(items, list) or len(items) > 3:
            raise ValueError("Expected at most three item entries per champion.")
        board[name] = {_name(i) for i in items} if "items" in slot else None
    return board


def _snapshot(key: tuple[int, str, str]) -> tuple[dict, str]:
    if key not in _SNAPSHOTS:
        raise RollPilotError("snapshot_unavailable", "No reference for this exact set, patch and locale.")
    identity, sha256 = _SNAPSHOTS[key]
    try:
        data = read_file(Path(__file__).with_name("snapshots") / f"{identity}.json", limit=64 * 1024)
        if digest(data) != sha256:
            raise ValueError("Wrong snapshot digest.")
        result = json.loads(data.decode(), object_pairs_hook=unique_object)
        if (result["id"] != identity or result["schema"] != 1
                or (result["set"], result["patch"], result["locale"]) != key
                or any(src["patch"] != key[1] for src in result["sources"].values())):
            raise ValueError("Wrong snapshot metadata.")
        return result, sha256
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as error:
        raise RollPilotError("snapshot_invalid", "Bundled reference failed verification.", status=1) from error


def compare(source: Path) -> dict:
    try:
        if source.is_symlink():
            raise ValueError("Choose an original JSON file.")
        match = json.loads(read_file(source, limit=32 * 1024).decode(), object_pairs_hook=unique_object)
        board = _board(match)
    except (ValueError, OSError, RecursionError) as error:
        raise RollPilotError("invalid_match", "Use a completed final-board JSON, one entry per unique unit.") from error
    snapshot, sha256 = _snapshot((match["set"], match["patch"], match["locale"]))
    rows = []
    for profile in snapshot["profiles"]:
        guide, card = profile["guide"], profile["card"]
        overlap = [name for name in guide["carries"] if normalize_name(name) in board]
        holder = normalize_name(card["holder"])
        items = board.get(holder)
        if holder not in board:
            state = "holder_not_listed"
        elif items is None:
            state = "unknown"
        else:
            state = "present" if normalize_name(card["item"]) in items else "not_listed"
        rows.append({**profile, "matched_carries": overlap, "item_observation": state})
    return {"mode": "post_match", "example": match.get("example", False),
            "placement": match["placement"], "board_names": len(board),
            "snapshot_sha256": sha256, **snapshot, "profiles": rows}


def describe(report: dict) -> str:
    kind = "Example" if report["example"] else "Post-match"
    lines = [f"{kind} #{report['placement']} · {report['id']} · community references only"]
    for profile in report["profiles"]:
        shared = profile["matched_carries"]
        guide = profile["guide"]
        lines.append(f"{guide['section']}: {len(shared)}/{len(guide['carries'])} · {', '.join(shared) or '—'}")
    return "\n".join(lines)


_ITEM_STATES = {
    "holder_not_listed": "không có tướng trong bản ghi",
    "unknown": "chưa ghi trang bị",
    "present": "có trong bản ghi",
    "not_listed": "không thấy trong danh sách đồ",
}

_STYLE = """
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#0a1424;color:#eff6ff}
*{box-sizing:border-box}body{margin:auto;max-width:760px;padding:18px 12px;font-size:15px;line-height:1.55}
header,section,footer{padding:16px;background:#15273d;border-radius:16px;margin:0 0 12px;border:1px solid #2a405b}
header{background:linear-gradient(125deg,#1c3656,#133330)}
small{font-weight:650;letter-spacing:.08em;text-transform:uppercase;color:#9eeccf}
h1,h2,p{margin:0}h1{font-size:clamp(25px,5vw,38px);margin:5px 0;letter-spacing:-.03em}
h2{display:flex;justify-content:space-between;align-items:center;font-size:19px}
p,footer{color:#bdd0e6;font-size:14px}p{margin-top:5px}strong{color:#ebf4ff}
span{display:inline-block;border-radius:8px;background:#263c55;padding:4px 8px;margin:8px 4px 4px 0}
.on{background:#174639;color:#a8f3d6}b{font-size:18px;color:#a8f3d6}
details{margin-top:8px;overflow-wrap:anywhere}summary{cursor:pointer;color:#accfff}
code{display:block;font-size:12px;overflow-wrap:anywhere}
@media(max-width:440px){section,header,footer{padding:13px}body{padding:10px 8px}}
"""


def render(report: dict) -> str:
    cards = []
    for profile in report["profiles"]:
        guide, card = profile["guide"], profile["card"]
        matched = profile["matched_carries"]
        chips = "".join(f'<span class="{"on" if name in matched else ""}">{escape(name)}</span>'
                        for name in guide["carries"])
        cards.append(f"""<section><h2>{escape(guide['section'])}
<b>{len(matched)}/{len(guide['carries'])} trùng</b></h2>
{chips}
<p><strong>Mobalytics</strong> · {escape(guide['economy'].replace('_', ' '))} cấp {guide['level']}</p>
<p><strong>TFT Ninja</strong> · {escape(card['section'])}: {escape(card['item'])}
({escape(card['holder'])}) · {_ITEM_STATES[profile['item_observation']]}.</p></section>""")
    sources = "".join(f"<p>{escape(key)} · {escape(value['checked_at'])}</p><code>{escape(value['url'])}</code>"
                      for key, value in report["sources"].items())
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline';
base-uri 'none'; form-action 'none'; connect-src 'none'">
<title>RollPilot · Đối chiếu sau trận</title><style>{_STYLE}</style></head>
<body><header><small>TFT · Set {report['set']} · Bản {escape(report['patch'])} · {escape(report['locale'])}</small>
<h1>{"Ví dụ · " if report["example"] else ""}Hạng {report['placement']} · {report['board_names']} tướng</h1>
<p>Đội hình cuối trận nhập tay. Màu xanh đánh dấu chủ lực trùng tên
với từng nhóm tham khảo, không phải tỷ lệ thắng.</p></header>
{''.join(cards)}
<footer><strong>Đối chiếu sau trận · {escape(report['snapshot_at'][:10])}</strong>
<p>Riot xác nhận bản cập nhật. Các nhóm và nhãn lối chơi do Mobalytics mô tả.
Mỗi ví dụ đồ là từ thẻ riêng của TFT Ninja. Đây không phải bảng xếp hạng hay chỉ dẫn trong trận.</p>
<details><summary>Nguồn và mã kiểm tra</summary>{sources}
<code>{escape(report['id'])} · SHA256 {report['snapshot_sha256']}</code></details></footer>
</body></html>"""


def review(source: Path, output: Path | None) -> dict:
    result = compare(source)
    if output is not None:
        try:
            write_new(output, render(result).encode())
        except OSError as error:
            raise RollPilotError("export_error", "Choose a new file in a writable directory.", status=1) from error
    return result
