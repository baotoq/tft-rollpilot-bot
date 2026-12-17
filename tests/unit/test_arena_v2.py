from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import pytest

from rollpilot import arena, arena_v2, benchmark
from rollpilot.arena_player import render_player


def test_benchmark_file_is_frozen():
    assert sha256(Path(benchmark.__file__).read_bytes()).hexdigest() == "4c17dc8c93b4cb4eb79f82eeb5fb484bb1d376d1a39a116e64ddaa050eca08d2"


@pytest.mark.parametrize("engine,digest", [
    (arena, "eeb732c00a63042bb4274f9eb63b58ac216b3745be86bd6980514d4cefe9981c"),
    (arena_v2, "cda6fb25b5f2077e2b036966035ad6add5f1058025a9db937c4236ad70910513"),
])
def test_rc4_replay_behavior_is_frozen(engine, digest):
    # RC5 adds an optional reserve cap. Pin actual full RC4 replays, with and
    # without audit data, as well as both legacy CSV/JSONL contracts.
    runs = [engine.simulate(seed=seed, style=style, audit=audit)
            for style in arena.STYLES for seed in (0, 1, 42, 1337, arena.MAX_SEED) for audit in (False, True)]
    assert sha256(json.dumps(runs, sort_keys=True, separators=(",", ":")).encode()).hexdigest() == digest


def test_extra_pilot_draw_does_not_move_rival_offers_pairing_or_jitter(monkeypatch):
    original = arena._prepare
    observed: dict[tuple[int, str], list] = {}
    shift = False

    def spy(e, rng, number, *, audit=False):
        if shift and e.name == "Pilot":
            arena._stall(rng, e.capacity)
        result = original(e, rng, number, audit=True)
        observed[number, e.name] = result["decision"]["draws"][0]["offers"]
        if not audit:
            result.pop("decision")
        return result

    monkeypatch.setattr(arena, "_prepare", spy)
    base = arena_v2.simulate(seed=42, style="tempo")
    captured = dict(observed)
    shift = True
    changed = arena_v2.simulate(seed=42, style="tempo")
    assert observed[1, "Pilot"] != captured[1, "Pilot"]
    for name, _ in arena.RIVALS:
        assert observed[1, name] == captured[1, name]

    compared_rosters = compared_pairs = 0
    for a, b in zip(base["rounds"], changed["rounds"], strict=False):
        a_powers, b_powers = ({e["name"]: e["power"] for e in r["entrants"]} for r in (a, b))
        a_fights, b_fights = ({tuple(c["entrants"]): c for c in r["combats"]} for r in (a, b))
        if a_powers.keys() == b_powers.keys():
            assert a_fights.keys() == b_fights.keys() and a["bye"] == b["bye"]
            compared_rosters += 1
        for pair in a_fights.keys() & b_fights.keys():
            left = [p - a_powers[n] for n, p in zip(pair, a_fights[pair]["scores"], strict=True)]
            right = [p - b_powers[n] for n, p in zip(pair, b_fights[pair]["scores"], strict=True)]
            assert left == right
            compared_pairs += 1
    assert compared_rosters >= 2 and compared_pairs >= 8


def test_entropy_event_identity_is_order_stable_and_independent():
    entropy = arena_v2.Entropy(42)
    entrants = [arena.Entrant(name, style) for name, style in arena.RIVALS]
    a, b = arena_v2._pair_roster(entrants, entropy, 4), arena_v2._pair_roster(entrants[::-1], entropy, 4)
    assert a == b
    base = entropy.key("stall", 1, ("Pilot",), 0)
    assert len({
        base, entropy.key("stall", 1, ("Pilot",), 1), entropy.key("stall", 2, ("Pilot",), 0),
        entropy.key("duel", 1, ("Pilot",), 0), entropy.key("stall", 1, ("Other",), 0),
        arena_v2.Entropy(43).key("stall", 1, ("Pilot",), 0),
    }) == 6


@pytest.mark.parametrize("seed", [0, 1, 17, 42, 880, arena.MAX_SEED])
@pytest.mark.parametrize("style", arena.STYLES)
def test_v2_terminal_and_conservation(seed, style):
    result = arena_v2.simulate(seed=seed, style=style, audit=True)
    assert result == arena_v2.simulate(seed=seed, style=style, audit=True)
    assert result["rules"] == "fictional-arena-v2" and result["entropy"] == "sha256-event-v1"
    assert 1 <= len(result["rounds"]) <= arena.MAX_ROUNDS
    assert result["winner"] == result["standings"][0]["name"]
    previous = {s["name"]: arena.START_VITALITY for s in result["standings"]}
    for r in result["rounds"]:
        before = {e["name"] for e in r["entrants"]}
        assert before == {name for name, hp in previous.items() if hp > 0}
        pairings = Counter(who for battle in r["combats"] for who in battle["entrants"])
        if r["bye"]:
            pairings[r["bye"]] += 1
        assert pairings == Counter(before)
        for b in r["combats"]:
            previous[b["loser"]] -= b["damage"]
        assert previous == r["vitality"]
        for e in r["entrants"]:
            economy = e["economy"]
            assert economy["close"] == economy["open"] + economy["supply"] - economy["recruit"] - economy["expand"] - economy["refresh"]
            assert economy["close"] >= 0 and len(e["crew"]) <= e["capacity"] <= arena.MAX_CAPACITY
    assert result["rounds"][-1]["remaining"] == 1 or len(result["rounds"]) == arena.MAX_ROUNDS


def test_player_data_cannot_escape_its_non_executable_block():
    replay = arena_v2.simulate(seed=42, style="tempo", audit=True)
    replay["rounds"][0]["entrants"][0]["name"] = "</script><img src=https://example.invalid/x>"
    html = render_player(replay)
    assert html.count("</script>") == 2
    assert r"\u003c/script\u003e\u003cimg" in html
    assert "<img src=" not in html and "connect-src 'none'" in html
    assert "script-src 'sha256-" in html and "innerHTML" not in html
    with pytest.raises(ValueError, match="fictional"):
        render_player({"synthetic": False})
