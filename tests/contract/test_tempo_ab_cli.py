from base64 import b64encode
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
import sys

import pytest


def test_installed_offline_tempo_experiment(tmp_path, installed_cli):
    shim = """
import runpy, sys
program, destination = sys.argv[1:]
def guard(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.exec"}:
        raise AssertionError(event)
sys.addaudithook(guard)
sys.argv[:] = [program, "tempo-ab", "--output", destination, "--json"]
try:
    runpy.run_path(program, run_name="__main__")
except SystemExit as error:
    assert error.code == 0
assert not {"cv2", "PIL", "urllib.request"} & sys.modules.keys()
"""
    program = Path(sys.executable).with_name("rollpilot")
    dest = tmp_path / "experiment"
    result = run([sys.executable, "-I", "-c", shim, str(program), str(dest)], cwd=tmp_path,
                 capture_output=True, text=True, encoding="utf-8", timeout=150)
    assert (result.returncode, result.stderr) == (0, "")
    summary = json.loads(result.stdout)
    assert summary == json.loads((dest / "summary.json").read_bytes())
    seen = set()
    for record in (dest / "SHA256SUMS.txt").read_text().splitlines():
        digest, filename = record.split("  ", 1)
        assert digest == sha256((dest / filename).read_bytes()).hexdigest()
        seen.add(filename)
    assert seen == {"summary.json", "matches.csv", "decisions.jsonl", "report.html"}
    with (dest / "matches.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    keys = [(r["split"], int(r["seed"]), int(r["floor"])) for r in rows]
    assert keys == [("development", seed, f) for seed in range(440000, 440150) for f in (2, 1, 0)] + [
        ("holdout", seed, f) for seed in range(940000, 940100) for f in (2, 0)]
    assert len(rows) == summary["matches"] == 650
    assert summary["protocol"]["frozen_cap"] == 0
    assert summary["protocol"]["synthetic"]
    heldout = [r for r in rows if r["split"] == "holdout"]
    for arm, floor in (("control", "2"), ("candidate", "0")):
        played = [r for r in heldout if r["floor"] == floor]
        stats = summary["holdout"][arm]
        assert stats["wins"]["count"] == sum(r["place"] == "1" for r in played)
        assert stats["top4"]["count"] == sum(int(r["place"]) <= 4 for r in played)
        assert stats["avg_place"] == sum(int(r["place"]) for r in played) / 100
        assert stats["early_ko"]["count"] == sum(0 < int(r["eliminated_in"] or 0) <= 6 for r in played)
    pairs = summary["paired"]
    assert (pairs["wins_gained"], pairs["wins_lost"], pairs["delta_early_ko"]) == (0, 1, 0)
    assert not pairs["keep_candidate"]
    recorded = Counter()
    with (dest / "decisions.jsonl").open(encoding="utf-8") as trace:
        for line in trace:
            row = json.loads(line)
            key = row["split"], row["seed"], row["floor"]
            recorded[key] += 1
            assert row["round"] == recorded[key]
            pilot = row["pilot"]
            if pilot:
                cap = 2
                if pilot["decision"]["under_pressure"] or row["round"] == 12:
                    cap = 0
                elif 2 <= row["round"] <= 6 and pilot["vitality_before"] <= 45:
                    cap = row["floor"]
                assert pilot["decision"]["reserve_target"] == cap
    assert recorded == {k: int(row["match_rounds"]) for k, row in zip(keys, rows, strict=True)}
    assert sum(recorded.values()) == summary["trace_rows"]
    page = (dest / "report.html").read_text(encoding="utf-8")
    assert "Giữ Tempo gốc" in page and "connect-src 'none'" in page
    assert not any(token in page for token in ("fetch(", "WebSocket(", " src=", " href=", str(tmp_path), "innerHTML"))
    script = re.search(r"<script>(.*?)</script>", page, re.DOTALL)
    assert script and "sha256-" + b64encode(sha256(script[1].encode()).digest()).decode() in page
    preview = re.search(r'id="pairs">(.*?)</script>', page, re.DOTALL)
    assert preview
    data = json.loads(preview[1])
    assert [pair["seed"] for pair in data] == list(range(940000, 940100))
    assert sum(bool(p["first_action"]) for p in data) == pairs["action_changed_seeds"] == 9
    assert sum(bool(p["first_cap"]) for p in data) == pairs["cap_changed_seeds"] == 34
    assert data[78]["places"] == [1, 5] and data[78]["first_action"] == 6
    refused = installed_cli("tempo-ab", "--output", dest, "--json")
    assert refused.returncode == 1 and json.loads(refused.stderr)["error"]["code"] == "export_error"


@pytest.mark.parametrize("args", [
    ("--seed", "930000"), ("--split", "holdout"), ("--floor", "1"),
    ("--live",), ("--image", "frame.png"), ("--data", "game.json"),
])
def test_no_seed_policy_or_external_data_overrides(args, installed_cli, tmp_path):
    out = tmp_path / "nope"
    result = installed_cli("tempo-ab", "--output", out, "--json", *args)
    assert (result.returncode, result.stdout, out.exists()) == (2, "", False)
    assert json.loads(result.stderr)["error"]["code"] == "invalid_arguments"
