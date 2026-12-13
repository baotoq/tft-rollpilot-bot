import json

import pytest


def test_canonical_json_and_parity(cli, software_cases):
    image = software_cases["match"]
    result = cli("recommend", image, "--target", "  mArKeR a ", "--target", "Marker A", "--json")
    assert (result.returncode, result.stderr) == (0, "")
    payload = json.loads(result.stdout)
    assert payload.pop("targets") == ["Marker A"]
    assert payload.pop("recommendation") == {
        "outcome": "stop", "reason": "Target found in slots 1 and 4.", "related_slots": [1, 4],
    }
    inspected = cli("inspect", image, "--json")
    assert (inspected.returncode, inspected.stderr) == (0, "")
    assert payload == json.loads(inspected.stdout)


@pytest.mark.parametrize(("case", "expected"), [
    ("match", "Stop — Target found in slots 1 and 4."),
    ("known", "Reroll — Checked all five slots and found no target."),
    ("uncertain", "Insufficient information — Check slots 2 and 4 again."),
])
def test_text_recommendation(cli, software_cases, case, expected):
    result = cli("recommend", software_cases[case], "--target", "Marker A")
    assert (result.returncode, result.stderr) == (0, "")
    assert len(result.stdout.splitlines()) == 7
    assert result.stdout.splitlines()[-1] == expected


@pytest.mark.parametrize(("targets", "invalid"), [
    ([], []),
    ([""], [""]),
    (["Marker A", " bad ", " ", "bad"], [" bad ", " ", "bad"]),
])
def test_invalid_targets_before_image(cli, software_cases, targets, invalid):
    args = [word for target in targets for word in ("--target", target)]
    result = cli("recommend", software_cases["missing"], *args, "--json")
    assert (result.returncode, result.stdout) == (2, "")
    payload = json.loads(result.stderr)
    assert set(payload) == {"error"}
    assert payload["error"]["code"] == "invalid_targets"
    assert payload["error"]["invalid_names"] == invalid


def test_invalid_targets_in_one_english_diagnostic(cli, software_cases):
    result = cli("recommend", software_cases["missing"], "--target", " bad ", "--target", " ")
    assert (result.returncode, result.stdout) == (2, "")
    assert len(result.stderr.splitlines()) == 1
    assert "' bad '" in result.stderr and "' '" in result.stderr


@pytest.mark.parametrize(("case", "code"), [
    ("missing", "unreadable_image"), ("unreadable", "unreadable_image"),
    ("wrong-size", "wrong_resolution"), ("no-shop", "shop_not_found"),
])
def test_recommend_image_failure(cli, software_cases, case, code):
    result = cli("recommend", software_cases[case], "--target", "Marker A", "--json")
    assert (result.returncode, result.stdout) == (2, "")
    payload = json.loads(result.stderr)
    assert set(payload) == {"error"}
    assert payload["error"]["code"] == code
    assert "invalid_names" not in payload["error"]


def test_syntax_then_profile_then_targets(installed_cli, tmp_path):
    profile = tmp_path / "missing.json"
    syntax = installed_cli("recommend", "--target", "Marker A", "--json", profile=profile)
    assert (syntax.returncode, syntax.stdout) == (2, "")
    assert json.loads(syntax.stderr)["error"]["code"] == "invalid_arguments"
    setup = installed_cli("recommend", "missing.png", "--json", profile=profile)
    assert (setup.returncode, setup.stdout) == (1, "")
    assert json.loads(setup.stderr)["error"]["code"] == "profile_error"
