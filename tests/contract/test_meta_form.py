"""The offline form must derive from the same verified snapshot as meta-review."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

import pytest

from rollpilot import meta_form, meta_review
from rollpilot.domain import RollPilotError


def test_installed_form_is_self_contained_and_pinned(installed_cli, tmp_path):
    path = tmp_path / "form.html"
    result = installed_cli("meta-form", "--html", path, "--json")
    assert (result.returncode, result.stderr) == (0, "")
    summary = json.loads(result.stdout)
    assert summary["mode"] == "post_match_form"
    page = path.read_text(encoding="utf-8")
    assert sha256(path.read_bytes()).hexdigest() == summary["html_sha256"]
    scripts = re.findall(r"<script>(.*?)</script>", page, re.S)
    assert len(scripts) == 1
    checksum = b64encode(sha256(scripts[0].encode()).digest()).decode("ascii")
    assert "script-src 'sha256-" + checksum + "'" in page
    assert "connect-src 'none'" in page and "form-action 'none'" in page
    assert not any(name in page for name in ("innerHTML", " src=", " href=", "fetch(", "localStorage",
                                              "sessionStorage", "XMLHttpRequest", " indexedDB", "eval("))
    data = json.loads(re.search(r"= (\{.*\});\n  const id", scripts[0])[1])
    snapshot, digest = meta_review._snapshot((19, "19.2", "en_US"))
    assert summary["snapshot"] == snapshot["id"] and data["reference"] == snapshot
    assert digest == data["digest"] == summary["snapshot_sha256"]
    fixture = Path(__file__).parents[2] / "examples" / "final-board-19.2.json"
    assert data["example"] == json.loads(fixture.read_bytes())
    assert data["observations"] == meta_review._ITEM_STATES
    for name in (" JAX ", "Aſhe", "Nasus", "QIYANA", "ß", "K'SANTE"):
        assert "".join(data["folds"].get(c, c) for c in name.strip()) == name.strip().casefold()
    assert "<" not in meta_form._script_data({"sample": "</script>\n"})


def test_offline_form_only_writes_new_files(installed_cli, tmp_path):
    for destination in ("one.html", "two.html"):
        output = installed_cli("meta-form", "--html", tmp_path / destination)
        assert output.returncode == 0 and "Post-match form" in output.stdout
    assert (tmp_path / "one.html").read_bytes() == (tmp_path / "two.html").read_bytes()
    path = tmp_path / "reserved.html"
    path.write_bytes(b"original")
    refused = installed_cli("meta-form", "--html", path, "--json")
    assert refused.returncode == 1 and json.loads(refused.stderr)["error"]["code"] == "export_error"
    assert path.read_bytes() == b"original"


def test_no_form_if_reference_corrupt(tmp_path, monkeypatch):
    monkeypatch.setattr(meta_review, "read_file", lambda *a, **k: b"{}")
    path = tmp_path / "blocked.html"
    with pytest.raises(RollPilotError) as error:
        meta_form.export(path)
    assert error.value.code == "snapshot_invalid" and not path.exists()
