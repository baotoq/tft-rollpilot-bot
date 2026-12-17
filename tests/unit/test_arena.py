from itertools import chain

import pytest

from rollpilot.arena import MAX_CAPACITY, MAX_CREW, MAX_ROUNDS, MAX_SEED, START_SHARDS, START_VITALITY, STYLES, simulate


def test_fictional_arena_replays_identically_and_styles_differ():
    results = {style: simulate(seed=42, style=style) for style in STYLES}
    assert all(result == simulate(seed=42, style=style) for style, result in results.items())
    assert results["forge"]["rounds"] != results["tempo"]["rounds"] != results["expand"]["rounds"]
    assert simulate(seed=41, style="expand")["rounds"] != results["expand"]["rounds"]
    assert (results["expand"]["winner"], len(results["expand"]["rounds"])) == ("Pilot", 11)
    assert any(
        e["stance"] == "Recover"
        for e in chain.from_iterable(r["entrants"] for r in results["forge"]["rounds"])
        if e["name"] == "Pilot"
    )


@pytest.mark.parametrize("seed", [*range(24), 42, 20261217, MAX_SEED])
@pytest.mark.parametrize("style", STYLES)
def test_capacity_economy_pairing_and_terminal_invariants(seed, style):
    replay = simulate(seed=seed, style=style)
    assert replay["synthetic"] is True and replay["seed"] == seed and replay["style"] == style
    assert 2 <= len(replay["rounds"]) <= MAX_ROUNDS
    assert [p["place"] for p in replay["standings"]] == list(range(1, 9))
    names = {p["name"] for p in replay["standings"]}
    assert len(names) == 8
    assert replay["winner"] == replay["standings"][0]["name"]
    previous_health = dict.fromkeys(names, START_VITALITY)
    balance = dict.fromkeys(names, START_SHARDS)
    capacities = dict.fromkeys(names, 2)
    knocked_out = {}
    previous_losses = dict.fromkeys(names, 0)
    for number, round_ in enumerate(replay["rounds"], 1):
        active = {name for name, value in previous_health.items() if value > 0}
        assert len(active) >= 2 and round_["round"] == number
        assert set(round_["vitality"]) == names
        assert {e["name"] for e in round_["entrants"]} == active
        fighters = list(chain.from_iterable(b["entrants"] for b in round_["combats"]))
        if len(active) % 2:
            assert round_["bye"] in active
            fighters.append(round_["bye"])
        else:
            assert round_["bye"] is None
        assert len(fighters) == len(active) and set(fighters) == active
        expected_health = dict(previous_health)
        for e in round_["entrants"]:
            name = e["name"]
            assert e["vitality_before"] == previous_health[name]
            assert e["loss_streak_before"] == previous_losses[name]
            pressure = previous_health[name] <= 30 or previous_losses[name] >= 2
            assert (e["stance"] == "Recover") == pressure
            assert capacities[name] <= e["capacity"] <= min(MAX_CAPACITY, capacities[name] + 1)
            capacities[name] = e["capacity"]
            assert 0 <= len(e["crew"]) <= e["capacity"]
            assert len({u["name"] for u in e["crew"]}) == len(e["crew"])
            assert 0 <= e["reserve_crew"] <= MAX_CREW - len(e["crew"])
            assert e["recruits"] >= e["fusions"] >= 0
            assert 0 <= e["refreshes"] <= STYLES[e["style"]].refreshes + 1
            money = e["economy"]
            assert all(type(value) is int and value >= 0 for value in money.values())
            assert money["open"] == balance[name]
            assert money["supply"] == 6 + money["reserve_bonus"] + money["recovery_bonus"]
            assert money["close"] == money["open"] + money["supply"] - money["recruit"] - money["expand"] - money["refresh"]
            assert money["refresh"] == 2 * e["refreshes"]
            balance[name] = money["close"]

        for combat in round_["combats"]:
            winner, loser = combat["winner"], combat["loser"]
            assert winner != loser and {winner, loser} == set(combat["entrants"])
            assert 0 < combat["damage"] <= previous_health[loser]
            assert combat["tie"] == (combat["scores"][0] == combat["scores"][1])
            if not combat["tie"]:
                assert winner == combat["entrants"][combat["scores"].index(max(combat["scores"]))]
            expected_health[loser] -= combat["damage"]
            previous_losses[winner] = 0
            previous_losses[loser] += 1
            assert combat["knockout"] == (expected_health[loser] == 0)
            if combat["knockout"]:
                knocked_out[loser] = number
        assert round_["vitality"] == expected_health
        assert round_["remaining"] == sum(v > 0 for v in expected_health.values())
        previous_health = expected_health

    alive = replay["rounds"][-1]["remaining"]
    assert alive >= 1
    assert replay["result"] == ("last-standing" if alive == 1 else "round-limit")
    if alive > 1:
        assert len(replay["rounds"]) == MAX_ROUNDS
    assert replay["standings"][0]["vitality"] == max(previous_health.values())
    assert {p["name"]: p["eliminated_in"] for p in replay["standings"] if p["eliminated_in"]} == knocked_out
    assert sum(row["wins"] for row in replay["standings"]) == sum(row["losses"] for row in replay["standings"])


@pytest.mark.parametrize("seed", [-1, MAX_SEED + 1, True, 11.7, "42"])
def test_seed_does_not_silently_coerce(seed):
    with pytest.raises(ValueError, match="Seed must be an integer"):
        simulate(seed=seed, style="forge")
