"""Post-match reference contract, exercised using the installed offline CLI."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import pytest

from rollpilot.domain import RollPilotError
from rollpilot import meta_review

EXAMPLE = Path(__file__).parents[2] / "examples" / "final-board-19.2.json"


def _match(tmp_path, **changes):
    data = json.loads(EXAMPLE.read_bytes())
    data.update(changes)
    path = tmp_path / "record.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_post_match_snapshot_and_static_html(installed_cli, tmp_path):
    html = tmp_path / "summary.html"
    result = installed_cli("meta-review", EXAMPLE, "--json", "--html", html)
    assert (result.returncode, result.stderr) == (0, "")
    report = json.loads(result.stdout)
    assert (report["mode"], report["placement"], report["board_names"]) == ("post_match", 3, 7)
    assert (report["set"], report["patch"], report["locale"]) == (19, "19.2", "en_US")
    assert report["id"] == "set19-19.2-en_US-20261217.1"
    snapshot = Path(meta_review.__file__).with_name("snapshots") / f"{report['id']}.json"
    assert sha256(snapshot.read_bytes()).hexdigest() == report["snapshot_sha256"] == "c0320921949443189abd4bf6910bb6930a0b5a3e9d145139bd7eae76cf7e94b2"
    assert list(report["sources"]) == ["mobalytics", "ninja", "riot"]
    assert report["sources"]["riot"]["kind"] == "official_patch"
    for source in report["sources"].values():
        assert source["url"].startswith("https://") and source["patch"] == "19.2"
        assert source["checked_at"] == report["snapshot_at"]
    for row in report["profiles"]:
        guide, card = row["guide"], row["card"]
        assert guide["source"] == "mobalytics" and card["source"] == "ninja"
        assert guide["level"] == 6 and guide["economy"] == "slow_roll"
        assert len(set(guide["carries"])) == 3 and card["holder"] in guide["carries"]
    assert [p["key"] for p in report["profiles"]] == ["seraguards", "deadly-duet", "pop-and-volley"]
    assert [p["matched_carries"] for p in report["profiles"]] == [["Seraphine", "Nasus", "Jax"], [], []]
    assert [p["item_observation"] for p in report["profiles"]] == ["present", "holder_not_listed",
                                                               "holder_not_listed"]
    page = html.read_text(encoding="utf-8")
    assert "3/3 trùng" in page and "Ví dụ · Hạng 3" in page and "connect-src 'none'" in page
    assert all(source["url"] in page for source in report["sources"].values())
    assert not any(token in page for token in ("<script", " src=", " href=", str(EXAMPLE), str(tmp_path)))
    refused = installed_cli("meta-review", EXAMPLE, "--json", "--html", html)
    assert refused.returncode == 1 and json.loads(refused.stderr)["error"]["code"] == "export_error"
    assert html.read_text(encoding="utf-8") == page


@pytest.mark.parametrize("changes,code", [
    ({"example": "false"}, "invalid_match"), ({"set": 18}, "snapshot_unavailable"), ({"patch": "19.1"}, "snapshot_unavailable"),
    ({"patch": "19.20"}, "snapshot_unavailable"), ({"patch": "19.2b"}, "snapshot_unavailable"),
    ({"patch": "16.24.1"}, "snapshot_unavailable"), ({"locale": "vi_VN"}, "snapshot_unavailable"),
    ({"status": "in_progress"}, "invalid_match"), ({"placement": True}, "invalid_match"),
    ({"placement": 9}, "invalid_match"), ({"board": []}, "invalid_match"),
    ({"board": [{"unit": "Vi"}, {"unit": " vi "}]}, "invalid_match"),
    ({"board": [{"unit": "Jax", "items": ["A"]*4}]}, "invalid_match"),
    ({"board": [{"unit": "Jax", "items": "no"}]}, "invalid_match"),
    ({"board": [{"unit": "\n"}]}, "invalid_match"), ({"player_name": "private"}, "invalid_match"),
    ({"patch": 19.2}, "invalid_match"), ({"set": 19.0}, "invalid_match"),
])
def test_invalid_or_unavailable_record(installed_cli, tmp_path, changes, code):
    source = _match(tmp_path, **changes)
    output = tmp_path / "not-written.html"
    result = installed_cli("meta-review", source, "--html", output, "--json")
    assert (result.returncode, result.stdout, output.exists()) == (2, "", False)
    assert json.loads(result.stderr)["error"]["code"] == code


def test_item_holder_unknown_typo_and_privacy(tmp_path, installed_cli):
    record = _match(tmp_path, example=False, board=[{"unit": " QIYANA "}, {"unit": "Ashe", "items": []},
                                     {"unit": "Jax", "items": ["titan's resolve"]},
                                     {"unit": "not-a-reference", "items": ["Infinity Edge"]}])
    report = meta_review.compare(record)
    assert [row["item_observation"] for row in report["profiles"]] == ["present", "unknown", "not_listed"]
    assert "not-a-reference" not in json.dumps(report)
    assert "not-a-reference" not in meta_review.render(report)
    plain = installed_cli("meta-review", record)
    assert plain.returncode == 0 and "Deadly Duet: 1/3" in plain.stdout and "Post-match" in plain.stdout


@pytest.mark.parametrize("payload", [b"[]", b'{"set":19,"set":19}', b"bad", b"A" * 32769])
def test_malformed_file(payload, tmp_path):
    path = tmp_path / "bad.json"
    path.write_bytes(payload)
    with pytest.raises(RollPilotError, match="completed"):
        meta_review.compare(path)


def test_reference_change_fails_closed(monkeypatch):
    monkeypatch.setattr(meta_review, "read_file", lambda *a, **k: b'{"modified":true}')
    with pytest.raises(RollPilotError, match="verification") as caught:
        meta_review._snapshot((19, "19.2", "en_US"))
    assert caught.value.code == "snapshot_invalid"


def test_no_network_device_or_arena(tmp_path):
    shim = """
import runpy, sys
def guard(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.posix_spawn"}:
        raise AssertionError(event)
sys.addaudithook(guard)
sys.argv[:] = [sys.argv[1], "meta-review", sys.argv[2], "--json"]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit as error:
    assert error.code == 0
assert not {"cv2", "PIL", "urllib.request", "rollpilot.vision", "rollpilot.arena_v2"} & sys.modules.keys()
"""
    program = Path(sys.executable).with_name("rollpilot")
    result = subprocess.run([sys.executable, "-I", "-c", shim, str(program), str(EXAMPLE)],
                            capture_output=True, text=True, encoding="utf-8", cwd=tmp_path, timeout=20)
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout)["mode"] == "post_match"
