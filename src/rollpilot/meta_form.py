"""Generate one self-contained final-board form from a verified RC6 reference."""
from __future__ import annotations

from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path

from . import meta_review
from .domain import RollPilotError
from .files import write_new

_KEY = (19, "19.2", "en_US")
# Same illustrative fixture as examples/final-board-19.2.json; tested for equality.
_EXAMPLE = {
    "example": True, "status": "completed", "set": 19, "patch": "19.2", "locale": "en_US",
    "placement": 3, "board": [{"unit": "Jax", "items": ["Titan's Resolve"]},
                             *({"unit": name} for name in ("Seraphine", "Nasus", "Vi", "Leona", "Kennen", "K'Sante"))],
}


def _script_data(data: dict) -> str:
    # A literal less-than sign could terminate the script even inside a JSON string.
    return json.dumps(data, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c").replace(">", r"\u003e")


def export(path: Path) -> dict:
    snapshot, digest = meta_review._snapshot(_KEY)
    # JS has no casefold(). Generate a Python 3.12 mapping, not a locale-sensitive
    # lowercase approximation; each browser performs only one lookup per character.
    folds = {c: c.casefold() for c in map(chr, range(0x110000)) if c.casefold() != c}
    data = _script_data({"reference": snapshot, "digest": digest, "example": _EXAMPLE,
                         "folds": folds, "observations": meta_review._ITEM_STATES})
    try:
        template = Path(__file__).with_name("meta_form.html").read_text(encoding="utf-8")
        script = Path(__file__).with_name("meta_form.js").read_text(encoding="utf-8")
        script = script.replace("__PINNED_DATA__", data)
        checksum = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
        page = template.replace("__SCRIPT_HASH__", checksum).replace("__SCRIPT__", script)
        write_new(path, page.encode("utf-8"))
    except OSError as error:
        raise RollPilotError("export_error", "Use a new HTML file in an existing writable folder.", status=1) from error
    return {"mode": "post_match_form", "snapshot": snapshot["id"], "snapshot_sha256": digest,
            "html_sha256": sha256(page.encode("utf-8")).hexdigest()}
