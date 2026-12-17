from html.parser import HTMLParser
import json
from pathlib import Path
from subprocess import run
import sys

import pytest


class OfflineHTML(HTMLParser):
    def handle_starttag(self, tag, attrs):
        assert tag not in {"script", "iframe", "img", "object", "link", "form", "video", "audio"}
        assert not any(k == "src" or k == "href" or k.startswith("on") for k, _ in attrs)


def test_installed_arena_and_saved_replay(installed_cli, tmp_path):
    out = tmp_path / "replay.html"
    args = ("simulate", "--style", "expand", "--seed", "42", "--json")
    result = installed_cli(*args, "--html", out, profile=tmp_path / "nonexistent-profile.json")
    replay = json.loads(result.stdout)
    assert (result.returncode, result.stderr, replay["result"]) == (0, "", "last-standing")
    assert replay["winner"] == "Pilot" and replay["standings"][0]["place"] == 1
    assert installed_cli(*args).stdout == result.stdout
    page = out.read_text(encoding="utf-8")
    assert page.count("<details>") == len(replay["rounds"]) == 11
    assert "default-src 'none'" in page and "Không kết nối hay điều khiển TFT" in page
    assert str(tmp_path) not in page
    OfflineHTML().feed(page)
    same = tmp_path / "second.html"
    assert installed_cli(*args, "--html", same).returncode == 0
    assert same.read_bytes() == out.read_bytes()
    refused = installed_cli(*args, "--html", out)
    assert refused.returncode != 0 and json.loads(refused.stderr)["error"]["code"] == "export_error"
    assert out.read_bytes() == same.read_bytes()


@pytest.mark.parametrize("args", [("--seed", "-1"), ("--seed", "4294967296"), ("--style", "other"),
                                 ("--profile", "shop.png"), ("--image", "shop.png"),
                                 ("--device", "emulator"), ("--live",)])
def test_invalid_or_game_inputs_fail_without_export(installed_cli, tmp_path, args):
    path = tmp_path / "replay.html"
    res = installed_cli("simulate", *args, "--json", "--html", path)
    assert (res.returncode, res.stdout) == (2, "")
    assert json.loads(res.stderr)["error"]["code"] == "invalid_arguments"
    assert not path.exists()


def test_arena_cli_no_network_or_process_launch(tmp_path):
    """Reject outbound connection attempts and subprocesses; do not rely on internet availability."""
    shim = """
import runpy
import sys
program, path = sys.argv[1:]
def guard(event, args):
    if event.startswith('socket.') or event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.exec'}:
        raise AssertionError(event)
sys.addaudithook(guard)
sys.argv[:] = [program, 'simulate', '--seed', '42', '--style', 'expand', '--json', '--html', path]
try:
    runpy.run_path(program, run_name='__main__')
except SystemExit as error:
    assert error.code == 0
assert not {'cv2', 'PIL', 'urllib.request'} & sys.modules.keys()
"""
    executable = Path(sys.executable).with_name("rollpilot")
    output = tmp_path / "guarded.html"
    result = run([sys.executable, "-I", "-c", shim, str(executable), str(output)],
                 cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=10)
    assert (result.returncode, result.stderr) == (0, "")
    assert json.loads(result.stdout)["winner"] == "Pilot" and output.is_file()
