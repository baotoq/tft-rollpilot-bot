from copy import deepcopy

import pytest

from rollpilot.arena import simulate
from rollpilot.benchmark import SEEDS, STYLES, Outcome, _difference, _summarize


def test_benchmark_audit_does_not_change_rc2_gameplay():
    audited = simulate(seed=42, style="expand", audit=True)
    plain = simulate(seed=42, style="expand")
    cleaned = deepcopy(audited)
    for round_ in cleaned["rounds"]:
        for prepared in round_["entrants"]:
            if prepared["name"] != "Pilot":
                assert "decision" not in prepared
                continue
            trace = prepared.pop("decision")
            draws = trace["draws"]
            assert trace["capacity_before"] <= prepared["capacity"]
            assert 0 <= trace["reserve_target"] <= 9
            assert len(draws) == 1 + prepared["refreshes"]
            assert all(len(draw["offers"]) == 3 for draw in draws)
            assert all(draw["end"] == "refresh" for draw in draws[:-1])
            assert draws[-1]["end"] in {"refresh_limit", "reserve_floor", "crew_ready"}
            recruits = [item for draw in draws for item in draw["recruited"]]
            assert sum(x["cost"] for x in recruits) == prepared["economy"]["recruit"]
            assert sum(x["fused"] for x in recruits) == prepared["fusions"]
            assert len(recruits) == prepared["recruits"]
    assert cleaned == plain


def test_bootstrap_is_paired_and_supports_exact_zero():
    draws = [(0, 0, 0), (1, 2, 0), (1, 2, 2), (2, 2, 2)]
    assert _difference((-1, -1, -1), draws) == {"delta": -1, "ci95": [-1, -1]}
    assert _difference((0, 0, 0), draws) == {"delta": 0, "ci95": [0, 0]}
    assert _difference((-1, 0, 1), draws) == {"delta": 0, "ci95": [-1, 1]}


def test_fixture_pairing_by_seed_and_metric_ties_not_row_order():
    def row(seed: int, style: str) -> Outcome:
        place = 1 + seed % 8
        return Outcome("heldout", seed, style, place, place <= 4, place == 1,
                       False, None, 10, 12, "round-limit")

    rows = [row(seed, style) for style in STYLES for seed in reversed(SEEDS["heldout"])]
    result = _summarize("heldout", rows)
    assert result["n_matches"] == 240
    assert result["n_pairs"] == 80 and set(result["lowest_mean_place"]) == set(STYLES)
    for estimate in result["contrasts"]:
        assert all(value == {"delta": 0, "ci95": [0, 0]} for value in estimate["metrics"].values())
    with pytest.raises(ValueError, match="incomplete"):
        _summarize("heldout", rows[:-1])
    with pytest.raises(ValueError, match="Duplicate"):
        _summarize("heldout", [*rows, rows[0]])
