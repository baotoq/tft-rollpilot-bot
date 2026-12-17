from base64 import b64encode
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import run
import sys

import pytest


def test_installed_v2_player_and_v1_default(installed_cli, tmp_path):
    player = tmp_path / "player.html"
    v2 = installed_cli("simulate", "--seed", "42", "--style", "tempo", "--rules", "v2", "--player", player, "--json")
    assert (v2.returncode, v2.stderr) == (0, "")
    replay = json.loads(v2.stdout)
    assert replay["rules"] == "fictional-arena-v2"
    assert replay["rounds"][0]["entrants"][0]["decision"]["draws"]
    page = player.read_text(encoding="utf-8")
    match = re.search(r"<script>(.*?)</script>", page, re.DOTALL)
    assert match and ("sha256-" + b64encode(sha256(match[1].encode()).digest()).decode()) in page
    assert 'id="seek"' in page and 'id="speed"' in page and 'id="step"' in page
    assert not any(token in page for token in ("fetch(", "WebSocket(", " src=", " href=", "https://", str(tmp_path)))
    v1 = installed_cli("simulate", "--seed", "42", "--style", "expand", "--json")
    explicit = installed_cli("simulate", "--seed", "42", "--style", "expand", "--rules", "v1", "--json")
    assert explicit.stdout == v1.stdout
    assert json.loads(v1.stdout)["winner"] == "Pilot"
    assert "decision" not in json.loads(v1.stdout)["rounds"][0]["entrants"][0]
    refused = installed_cli("simulate", "--rules", "v2", "--player", player, "--json")
    assert refused.returncode != 0 and player.read_text(encoding="utf-8") == page


def test_fixed_evaluation_no_data_or_network_under_installed_cli(tmp_path):
    shim = """
import runpy, sys
program, dest = sys.argv[1:]
def guard(event, args):
    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'}:
        raise AssertionError(event)
sys.addaudithook(guard)
sys.argv[:] = [program, 'evaluate', '--output', dest, '--json']
try:
    runpy.run_path(program, run_name='__main__')
except SystemExit as error:
    assert error.code == 0
assert not {'cv2', 'PIL', 'urllib.request'} & sys.modules.keys()
"""
    program = Path(sys.executable).with_name("rollpilot")
    dest = tmp_path / "evaluation"
    result = run([sys.executable, "-I", "-c", shim, str(program), str(dest)], cwd=tmp_path,
                 capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert (result.returncode, result.stderr) == (0, "")
    summary = json.loads(result.stdout)
    assert summary == json.loads((dest / "evaluation.json").read_bytes())
    assert summary["protocol"]["seeds"] == {"first": 930000, "last": 930099, "count": 100}
    assert summary["protocol"]["style"] == "tempo"
    # Complete RC4 CLI output, independent of package/source provenance.
    assert sha256((dest / "matches.csv").read_bytes()).hexdigest() == "289ae1d1ff9b8162c3fc4fe41cb8fc56241645138e802a5e42231d6ec854adee"
    assert sha256((dest / "decisions.jsonl").read_bytes()).hexdigest() == "c3691b7ce165b625ad7ec6d18a9e46537bdacae7c6f163a6e1c0c16f08764094"
    seen = set()
    for line in (dest / "SHA256SUMS.txt").read_text().splitlines():
        expected, name = line.split("  ", 1)
        assert expected == sha256((dest / name).read_bytes()).hexdigest()
        seen.add(name)
    assert seen == {"evaluation.json", "matches.csv", "decisions.jsonl", "report.html"}
    with (dest / "matches.csv").open(encoding="utf-8", newline="") as f:
        matches = list(csv.DictReader(f))
    metrics = summary["metrics"]
    assert [int(r["seed"]) for r in matches] == list(range(930000, 930100))
    assert {r["style"] for r in matches} == {"tempo"}
    assert len(matches) == summary["matches"] == 100
    assert metrics["wins"]["count"] == sum(r["place"] == "1" for r in matches)
    assert metrics["top4"]["count"] == sum(int(r["place"]) <= 4 for r in matches)
    assert metrics["early_ko"]["count"] == sum(0 < int(r["eliminated_in"] or 0) <= 6 for r in matches)
    assert metrics["avg_place"] == sum(int(r["place"]) for r in matches) / 100
    assert summary["trace_rows"] == sum(int(r["match_rounds"]) for r in matches)
    assert "tỷ lệ thắng TFT" in (dest / "report.html").read_text()


@pytest.mark.parametrize("args", [("--seed", "930000"), ("--style", "forge"), ("--rules", "v1"),
                                 ("--live",), ("--image", "screen.png"), ("--client", "device")])
def test_evaluation_has_no_external_or_seed_selection_options(installed_cli, tmp_path, args):
    dest = tmp_path / "evaluation"
    result = installed_cli("evaluate", "--output", dest, "--json", *args)
    assert (result.returncode, result.stdout, dest.exists()) == (2, "", False)
    assert json.loads(result.stderr)["error"]["code"] == "invalid_arguments"
