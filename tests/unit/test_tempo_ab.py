from random import Random

import pytest

from rollpilot import arena, arena_evaluation, arena_v2, benchmark, tempo_ab as ab
from rollpilot.benchmark import Outcome


def _row(seed, place=4, early=False):
    return Outcome("holdout", seed, "tempo", place, place <= 4, place == 1,
                   early, 6 if early else None, 0 if early else 10, 12, "round-limit")


def test_experiment_is_disjoint_from_every_prior_evaluation():
    old = set(arena_evaluation.SEEDS).union(*benchmark.SEEDS.values())
    assert not (old & set(ab.DEVELOPMENT) or old & set(ab.HOLDOUT))
    assert set(ab.DEVELOPMENT).isdisjoint(ab.HOLDOUT)
    assert ab.DEVELOPMENT == range(440000, 440150)
    assert ab.HOLDOUT == range(940000, 940100)
    assert ab.CONTROL == arena.STYLES["tempo"].reserve == 2


@pytest.mark.parametrize("number,hp,losses,expected", [
    (1, 45, 0, 2), (2, 45, 0, 1), (6, 31, 1, 1), (7, 45, 0, 2),
    (4, 46, 0, 2), (4, 30, 0, 0), (6, 43, 2, 0), (12, 75, 0, 0),
])
def test_only_lowers_the_floor_under_the_preregistered_conditions(number, hp, losses, expected):
    pilot = arena.Entrant("Pilot", "tempo", vitality=hp, losses=losses)
    result = ab._pilot(pilot, Random(10), number, audit=True, floor=1)
    assert result["decision"]["reserve_target"] == expected


def test_intervention_is_pilot_only_and_cannot_leak_to_later_runs(monkeypatch):
    original = arena._prepare
    seen = []

    def prepare(entrant, rng, number, *, audit=False, reserve_cap=None):
        if reserve_cap is not None:
            seen.append((entrant.name, number, entrant.vitality, reserve_cap))
        return original(entrant, rng, number, audit=audit, reserve_cap=reserve_cap)

    monkeypatch.setattr(arena, "_prepare", prepare)
    before = arena_v2.simulate(seed=42, style="tempo", audit=True)
    for seed in range(6):
        ab._match(seed, 0)
    assert seen and all(n == "Pilot" and 2 <= r <= 6 and hp <= 45 and v == 0 for n, r, hp, v in seen)
    seen.clear()
    assert ab._match(42, ab.CONTROL) == before
    assert not seen


def test_selection_order_including_smallest_change_on_full_tie():
    good, bad = _row(0, 1), _row(0, 6, True)
    assert ab._select({1: [bad], 0: [good]}) == 0
    assert ab._select({1: [bad], 0: [_row(0, 7)]}) == 0
    assert ab._select({1: [_row(0, 2), _row(1, 7)], 0: [_row(0, 3), _row(1, 4)]}) == 0
    assert ab._select({1: [_row(0, 3)], 0: [_row(0, 2)]}) == 0
    assert ab._select({1: [good], 0: [good]}) == 1


def test_development_drift_stops_before_holdout(monkeypatch, tmp_path):
    monkeypatch.setattr(ab, "DEVELOPMENT", range(2))
    monkeypatch.setattr(ab, "_select", lambda _: 1)
    original = ab._match

    def guarded(seed, floor):
        assert seed in ab.DEVELOPMENT
        return original(seed, floor)

    monkeypatch.setattr(ab, "_match", guarded)
    with pytest.raises(ValueError, match="Holdout not opened"):
        ab.export(tmp_path / "bad", "test")
    assert not (tmp_path / "bad").exists()


def test_pairing_is_by_seed_and_counts_wins_not_matches():
    controls = [_row(i) for i in range(6)]
    wins = [_row(i, 1) for i in range(6)]
    result = ab._paired(controls, wins)
    assert result["keep_candidate"] and result["wins_gained"] == 6
    assert result["exact_two_sided_p"] == 0.03125
    ties = ab._paired(wins, wins)
    assert not ties["keep_candidate"] and ties["exact_two_sided_p"] is None
    assert not ab._paired(controls, wins[:5] + [_row(5, 8, True)])["keep_candidate"]
    with pytest.raises(ValueError):
        ab._paired(controls, wins[::-1])
    with pytest.raises(ValueError):
        ab._paired(controls, wins[:5])
    with pytest.raises(ValueError):
        ab._paired([controls[0]] * 2, [wins[0]] * 2)


def test_early_knockout_is_inclusive_independent_of_place():
    for number, expected in ((None, False), (6, True), (7, False)):
        replay = {"standings": [{"name": "Pilot", "place": 3, "eliminated_in": number, "vitality": 0}],
                  "focus": "Pilot", "rounds": [{}] * 12, "result": "round-limit", "seed": 1}
        outcome = ab._outcome("holdout", replay)
        assert outcome.top4 and outcome.early_elimination is expected
