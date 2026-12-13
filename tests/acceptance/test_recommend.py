import json
import subprocess

from rollpilot.decision import decide
from rollpilot.domain import Slot

_REQUIRED_ERRORS = {
    "unreadable": "unreadable_image",
    "wrong-size": "wrong_resolution",
    "no-shop": "shop_not_found",
    "unrelated": "shop_not_found",
    "missing-targets": "invalid_targets",
    "blank-target": "invalid_targets",
    "unsupported-target": "invalid_targets",
}
_SCENARIOS = {
    "match.png": ("stop", [1, 4]),
    "known.png": ("reroll", [1, 2, 3, 4, 5]),
    "uncertain.png": ("insufficient_information", [2]),
}
_REASON_FACTS = {
    "stop": ("Target found",),
    "reroll": ("Checked all five slots", "found no target"),
    "insufficient_information": ("Check", "again"),
}


def check_recommendation(actual, expected):
    if not isinstance(actual, dict) or set(actual) != {"outcome", "reason", "related_slots"}:
        return False
    facts = expected.get("reason_contains", ())
    return (
        actual["outcome"] == expected["outcome"]
        and actual["related_slots"] == expected["related_slots"]
        and isinstance(actual["reason"], str)
        and all(fact in actual["reason"] for fact in (*_REASON_FACTS[expected["outcome"]], *facts))
        and all(str(index) in actual["reason"] for index in expected["related_slots"]
                if expected["outcome"] != "reroll")
    )


def test_recommendation_errors_and_direct_cases(
    acceptance_cases, evidence_dir, installed_cli, profile_metadata
):
    _, manifest = acceptance_cases
    profile_path, _ = profile_metadata
    errors = {}
    for case in manifest["errors"]:
        kind = case["kind"]
        assert case["expected"]["code"] == _REQUIRED_ERRORS[kind]
        result = installed_cli(
            case["args"][0], case["image"], *case["args"][1:], "--json", profile=profile_path,
        )
        try:
            payload = json.loads(result.stderr)
        except ValueError:
            payload = {}
        error = payload.get("error", {})
        ok = (
            result.returncode == 2 and result.stdout == "" and set(payload) == {"error"}
            and isinstance(error.get("message"), str)
            and all(error.get(key) == value for key, value in case["expected"].items()
                    if key != "message_contains")
            and all(fact in error["message"] for fact in case["expected"]["message_contains"])
        )
        if "invalid_names" in case["expected"]:
            ok &= isinstance(error.get("invalid_names"), list)
        else:
            ok &= "invalid_names" not in error
        errors[case["id"]] = {"kind": kind, "expected": case["expected"], "passed": ok,
                              "exit": result.returncode, "stdout": result.stdout,
                              "stderr": result.stderr}
    decisions = {}
    coverage = set()
    for case in manifest["decisions"]:
        assert case["id"] not in decisions
        slots = tuple(Slot(**{**value, "box": tuple(value["box"])}) for value in case["slots"])
        assert [slot.index for slot in slots] == [1, 2, 3, 4, 5]
        assert case["targets"]
        result = decide(slots, tuple(case["targets"]))
        observed = {"outcome": result.outcome, "related_slots": list(result.related_slots),
                    "reason": result.reason}
        expected = case["expected"]
        coverage.add((expected["outcome"], any(slot.state == "unknown" for slot in slots)))
        decisions[case["id"]] = {"passed": check_recommendation(observed, expected),
                                 "expected": expected, "observed": observed}
    record = {"errors": errors, "decisions": decisions}
    (evidence_dir / "decision-and-errors.json").write_text(
        json.dumps(record, indent=2), encoding="utf-8"
    )
    assert set(_REQUIRED_ERRORS) == {error["kind"] for error in errors.values()}
    assert {("stop", False), ("stop", True), ("reroll", False),
            ("insufficient_information", True)} <= coverage
    assert all(result["passed"] for result in (*errors.values(), *decisions.values()))


def test_saved_image_recommendations_and_latency(
    acceptance_cases, installed_cli, evidence_dir, profile_metadata, position_matches_label
):
    baseline, manifest = acceptance_cases
    profile_path, _ = profile_metadata
    timings = []
    cases = []
    scenarios = set()
    canonical_names = {name.casefold(): name for name in baseline["catalog"]}
    for case in manifest["shops"]:
        expected = case["recommendation"]
        name = case["image"].name
        if name in _SCENARIOS:
            assert name not in scenarios
            scenarios.add(name)
            assert (expected["outcome"], expected["related_slots"]) == _SCENARIOS[name]
        args = [word for name in case["targets"] for word in ("--target", name)]
        canonical = list(dict.fromkeys(canonical_names[name.strip().casefold()] for name in case["targets"]))
        diagnostic = None
        observed = {}
        try:
            result = installed_cli(
                "recommend", case["image"], *args, "--json", profile=profile_path, timings=timings
            )
            if result.returncode == 0 and not result.stderr:
                observed = json.loads(result.stdout)
            else:
                diagnostic = {"exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        except (subprocess.TimeoutExpired, ValueError) as error:
            diagnostic = str(error)
        complete = (
            isinstance(observed, dict)
            and observed.get("image") == str(case["image"])
            and [observed.get("width"), observed.get("height")] == baseline["resolution"]
            and observed.get("profile_id") == baseline["profile_id"]
            and isinstance(observed.get("slots"), list) and len(observed["slots"]) == 5
            and [slot.get("index") for slot in observed["slots"] if isinstance(slot, dict)] == [1, 2, 3, 4, 5]
            and observed.get("targets") == canonical
            and isinstance(observed.get("recommendation"), dict)
            and set(observed["recommendation"]) == {"outcome", "related_slots", "reason"}
        )
        positions_match = complete and all(
            position_matches_label(actual, labeled, case["slots"])
            for actual, labeled in zip(observed["slots"], case["slots"], strict=True)
        )
        decision_correct = complete and check_recommendation(observed["recommendation"], expected)
        cases.append({
            "id": case["id"], "path": case["path"], "sha256": case["sha256"],
            "seconds": timings[-1], "complete_within_three_seconds": complete and timings[-1] <= 3,
            "decision_correct": decision_correct, "positions_match": positions_match,
            "expected": expected, "labeled_slots": case["slots"], "observed": observed,
            "label_differences": [
                {"expected": labeled, "observed": actual}
                for actual, labeled in zip(observed["slots"], case["slots"], strict=True)
                if (actual.get("state"), actual.get("name")) != (labeled["state"], labeled["name"])
            ] if complete else case["slots"],
            "diagnostic": diagnostic,
        })
    within_limit = sum(case["complete_within_three_seconds"] for case in cases)
    record = {
        "baseline": baseline, "attempts": len(cases), "within_three_seconds": within_limit,
        "sorted_seconds": sorted(timings), "cases": cases,
    }
    (evidence_dir / "recommend.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    assert scenarios == _SCENARIOS.keys()
    assert all(case["decision_correct"] and case["positions_match"] for case in cases)
    assert within_limit / len(cases) >= 0.95
