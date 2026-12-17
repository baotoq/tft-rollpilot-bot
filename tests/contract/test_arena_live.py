"""Contract for the incremental synthetic match and its bounded loopback interface."""
from __future__ import annotations

from hashlib import sha256
from base64 import b64encode
from http.client import HTTPConnection
import json
import re
from threading import Thread

import pytest

from rollpilot import arena, arena_v2
from rollpilot.arena_live import LocalServer, Match


@pytest.mark.parametrize("style", arena.STYLES)
@pytest.mark.parametrize("seed", [0, 42, arena.MAX_SEED])
def test_one_pull_one_round_and_identical_terminal_snapshot(seed, style):
    expected = arena_v2.simulate(seed=seed, style=style, audit=True)
    stream = arena_v2.steps(seed=seed, style=style)
    for index, expected_row in enumerate(expected["rounds"]):
        row, final = next(stream)
        assert row == expected_row
        if index < len(expected["rounds"]) - 1:
            assert final is None
        else:
            assert final == {k: expected[k] for k in ("result", "winner", "standings")}
    with pytest.raises(StopIteration):
        next(stream)


def test_no_lookahead_or_further_work_after_stop(monkeypatch):
    expected = arena_v2.simulate(seed=42, style="tempo", audit=True)
    prepared = []
    prepare = arena._prepare

    def observe(entrant, rng, number, **kwargs):
        prepared.append(number)
        return prepare(entrant, rng, number, **kwargs)

    monkeypatch.setattr(arena, "_prepare", observe)
    match = Match()
    run = match.apply({"action": "start", "seed": 42, "style": "tempo"})["run"]
    assert not prepared
    step = {"action": "step", "run": run, "after": 0}
    first = match.apply(step)
    assert first == {"row": expected["rounds"][0], "final": None}
    assert prepared == [1] * 8
    # Changing an emitted snapshot must not alter any future round.
    first["row"]["vitality"].clear()
    first["row"]["entrants"][0]["crew"].clear()
    first["row"]["entrants"][0]["decision"]["draws"].clear()
    with pytest.raises(LookupError):
        match.apply(step)
    assert prepared == [1] * 8
    assert match.apply({**step, "after": 1})["row"] == expected["rounds"][1]
    assert max(prepared) == 2
    assert match.apply({"action": "stop", "run": run, "after": 2}) == {"stopped": True}
    with pytest.raises(LookupError):
        match.apply({**step, "after": 2})
    assert max(prepared) == 2


def test_restart_invalidates_stale_tab_and_finishes_once():
    match = Match()
    start = {"action": "start", "seed": 17, "style": "expand"}
    old = match.apply(start)
    match.apply({"action": "step", "after": 0, "run": old["run"]})
    new = match.apply(start)
    assert new["run"] != old["run"]
    with pytest.raises(LookupError):
        match.apply({"action": "stop", "after": 1, "run": old["run"]})
    expected = arena_v2.simulate(seed=17, style="expand", audit=True)
    for i, row in enumerate(expected["rounds"]):
        event = match.apply({"action": "step", "after": i, "run": new["run"]})
        assert event["row"] == row
    assert event["final"]["standings"] == expected["standings"]
    with pytest.raises(LookupError):
        match.apply({"action": "step", "after": len(expected["rounds"]), "run": new["run"]})


@pytest.mark.parametrize("data", [
    None, [], {}, {"action": "start", "seed": 1, "style": "tempo", "file": "forbidden"},
    {"action": "start", "seed": True, "style": "tempo"},
    {"action": "start", "seed": -1, "style": "tempo"},
    {"action": "start", "seed": arena.MAX_SEED + 1, "style": "tempo"},
    {"action": "start", "seed": 2, "style": []},
    {"action": "start", "seed": 1, "style": "unknown"},
    {"action": "step", "after": False, "run": "x"},
])
def test_invalid_session_inputs(data):
    with pytest.raises(ValueError):
        Match().apply(data)


@pytest.fixture
def server():
    with LocalServer() as local:
        worker = Thread(target=local.serve_forever, daemon=True)
        worker.start()
        try:
            yield local
        finally:
            local.shutdown()
            worker.join(3)
            assert not worker.is_alive()


def request(server, method, path, data=None, **headers):
    connection = HTTPConnection(*server.server_address, timeout=3)
    try:
        connection.request(method, path, data, headers)
        response = connection.getresponse()
        return response.status, response.read(), response.headers
    finally:
        connection.close()


def test_local_page_and_bounded_command_interface(server):
    assert server.server_address[0] == "127.0.0.1"
    root = server.path_prefix
    status, page, headers = request(server, "GET", root)
    assert status == 200
    assert headers["Cache-Control"] == "no-store"
    script = re.search(b"<script>(.+)</script>", page, re.S)[1]
    csp = headers["Content-Security-Policy"]
    assert "sha256-" + b64encode(sha256(script).digest()).decode() in csp
    assert "connect-src 'self'" in csp and "frame-ancestors 'none'" in csp
    assert b"innerHTML" not in page and b"standings\":" not in page
    for wrong in ("/", root + "tick", root + "other", root + "?seed=9"):
        assert request(server, "GET", wrong)[0] == 404
    assert request(server, "GET", root, Host="localhost")[0] == 404
    url = root + "tick"
    session = {"Origin": "http://" + server.authority, "Content-Type": "application/json"}
    body = json.dumps({"action": "start", "style": "tempo", "seed": 42})
    assert request(server, "POST", url, body)[0] == 403
    assert request(server, "POST", url, body, **{**session, "Origin": "null"})[0] == 403
    assert request(server, "POST", url, body, **{**session, "Content-Type": "text/plain"})[0] == 403
    assert request(server, "POST", url, "x" * 257, **session)[0] == 413
    assert request(server, "POST", url, "{", **session)[0] == 400
    status, data, _ = request(server, "POST", url, body, **session)
    assert status == 200 and "row" not in json.loads(data)
    cmd = json.dumps({"action": "step", "run": json.loads(data)["run"], "after": 0})
    status, data, _ = request(server, "POST", url, cmd, **session)
    assert status == 200 and json.loads(data)["row"]["round"] == 1 and json.loads(data)["final"] is None
    assert request(server, "POST", url, cmd, **session)[0] == 409
