import csv
from hashlib import sha256
import json
from pathlib import Path
from subprocess import run
import sys

import pytest


def test_full_benchmark_and_complete_artifacts(installed_cli, tmp_path):
    out = tmp_path / "experiment"
    result = installed_cli("benchmark", "--output", out, "--json", profile=tmp_path / "ignore-this-profile")
    assert (result.returncode, result.stderr) == (0, "")
    summary = json.loads(result.stdout)
    assert summary == json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["matches"] == 600 and summary["synthetic"]
    assert summary["protocol"]["fixtures"] == {
        "tuning": {"first": 410000, "last": 410119, "pairs": 120},
        "heldout": {"first": 910000, "last": 910079, "pairs": 80},
    }
    assert len(summary["provenance"]["arena_py"]) == 64
    # Complete RC4 CLI output, independent of package/source provenance.
    assert sha256((out / "matches.csv").read_bytes()).hexdigest() == "c94f54ad2c0b8c43969e59e1a558f8b2907da35ca10795148be835801de4c857"
    assert sha256((out / "decisions.jsonl").read_bytes()).hexdigest() == "6445e5fa5ab8b6a294350527a4e44f5878a4a9f0768b6710906928adda93de5c"
    seen = set()
    for record in (out / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines():
        digest, filename = record.split("  ", 1)
        assert digest == sha256((out / filename).read_bytes()).hexdigest()
        seen.add(filename)
    assert seen == {"summary.json", "matches.csv", "decisions.jsonl", "report.html"}

    with (out / "matches.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    keys = [(row["split"], int(row["seed"]), row["style"]) for row in rows]
    assert len(set(keys)) == len(keys) == 600
    assert all(int(r["top4"]) == (int(r["place"]) <= 4) for r in rows)
    assert all(int(r["early_elimination"]) == (0 < int(r["eliminated_in"] or 0) <= 6) for r in rows)
    with (out / "decisions.jsonl").open(encoding="utf-8") as handle:
        trace = [json.loads(line) for line in handle]
    match_rounds = sum(int(row["match_rounds"]) for row in rows)
    assert len(trace) == summary["trace_rows"] == match_rounds
    assert {(r["split"], r["seed"], r["style"]) for r in trace} == set(keys)
    assert all(r["pilot_vitality_after"] == 0 for r in trace if r["pilot"] is None)
    assert trace[0]["pilot"]["decision"]["draws"][0]["offers"]
    for style, stats in summary["splits"]["heldout"]["results"].items():
        actual = [r for r in rows if r["style"] == style and r["split"] == "heldout"]
        assert len(actual) == 80
        assert stats["win"]["count"] == sum(int(r["win"]) for r in actual)
        assert stats["avg_place"] == sum(int(r["place"]) for r in actual) / 80
    page = (out / "report.html").read_text(encoding="utf-8")
    assert not any(token in page for token in ("<script", " src=", " href=", "https://", str(tmp_path)))
    assert "default-src 'none'" in page and "không phải tỷ lệ thắng TFT" in page
    assert "Loại sớm" in page and "bootstrap theo seed" in page

    refused = installed_cli("benchmark", "--output", out, "--json")
    assert refused.returncode == 1 and json.loads(refused.stderr)["error"]["code"] == "export_error"
    assert json.loads((out / "summary.json").read_bytes()) == summary


def test_installed_benchmark_is_deterministic_without_sockets_or_processes(tmp_path):
    shim = """
import runpy, sys
program, destination = sys.argv[1:]
def guard(event, args):
    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'}:
        raise AssertionError(event)
sys.addaudithook(guard)
sys.argv[:] = [program, 'benchmark', '--split', 'heldout', '--output', destination, '--json']
try:
    runpy.run_path(program, run_name='__main__')
except SystemExit as error:
    assert error.code == 0
assert not {'cv2', 'PIL', 'urllib.request'} & sys.modules.keys()
"""
    program = Path(sys.executable).with_name("rollpilot")
    rendered = []
    for index in range(2):
        path = tmp_path / f"isolated-{index}"
        result = run([sys.executable, "-I", "-c", shim, str(program), str(path)], cwd=tmp_path,
                     capture_output=True, text=True, encoding="utf-8", timeout=30)
        assert (result.returncode, result.stderr) == (0, "")
        assert json.loads(result.stdout)["matches"] == 240
        rendered.append({f.name: f.read_bytes() for f in path.iterdir()})
    assert rendered[0] == rendered[1]


@pytest.mark.parametrize("args", [("--live",), ("--image", "stream.png"), ("--profile", "profile.json"),
                                 ("--data", "input.json"), ("--seed", "1"), ("--split", "tune")])
def test_benchmark_refuses_external_or_unknown_inputs(installed_cli, tmp_path, args):
    out = tmp_path / "results"
    result = installed_cli("benchmark", "--output", out, "--json", *args)
    assert (result.returncode, result.stdout, out.exists()) == (2, "", False)
    assert json.loads(result.stderr)["error"]["code"] == "invalid_arguments"
