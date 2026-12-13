import json

import pytest


def test_json_inspection(cli, software_cases):
    image = software_cases["match"]
    result = cli("inspect", image, "--json")
    assert (result.returncode, result.stderr) == (0, "")
    payload = json.loads(result.stdout)
    assert payload == {
        "image": str(image), "width": 1280, "height": 720, "profile_id": "software-check-en",
        "slots": [
            {"index": 1, "box": [154, 547, 160, 100], "state": "champion", "name": "Marker A"},
            {"index": 2, "box": [349, 547, 160, 100], "state": "unknown", "name": None},
            {"index": 3, "box": [544, 547, 160, 100], "state": "empty", "name": None},
            {"index": 4, "box": [739, 547, 160, 100], "state": "champion", "name": "Marker A"},
            {"index": 5, "box": [934, 547, 160, 100], "state": "champion", "name": "Marker B"},
        ],
    }


def test_text_inspection(cli, software_cases):
    result = cli("inspect", software_cases["uncertain"])
    assert (result.returncode, result.stderr) == (0, "")
    header, *slots = result.stdout.splitlines()
    assert str(software_cases["uncertain"]) in header
    assert "1280" in header and "720" in header
    assert slots == [
        "1. [150, 550, 160, 100] Marker B",
        "2. [345, 550, 160, 100] Unknown",
        "3. [540, 550, 160, 100] Confirmed empty",
        "4. [735, 550, 160, 100] Unknown",
        "5. [930, 550, 160, 100] Marker B",
    ]


@pytest.mark.parametrize(("case", "code", "facts"), [
    ("missing", "unreadable_image", ("missing.png",)),
    ("unreadable", "unreadable_image", ("unreadable.bin",)),
    ("truncated", "unreadable_image", ("truncated.png",)),
    ("wrong-size", "wrong_resolution", ("1280 × 719", "1280 × 720")),
    ("no-shop", "shop_not_found", ("shop",)),
    ("inconsistent", "shop_not_found", ("shop",)),
])
def test_image_errors(cli, software_cases, case, code, facts):
    result = cli("inspect", software_cases[case], "--json")
    assert (result.returncode, result.stdout) == (2, "")
    error = json.loads(result.stderr)["error"]
    assert set(error) == {"code", "message"}
    assert error["code"] == code
    assert all(fact in error["message"] for fact in facts)


@pytest.mark.parametrize("args", [
    ("inspect", "--json"),
    ("inspect", "missing.png", "--target", "Marker A", "--json"),
    ("inspect", "missing.png", "--js", "--json"),
])
def test_syntax_before_profile(installed_cli, args, tmp_path):
    result = installed_cli(*args, profile=tmp_path / "missing.json")
    assert (result.returncode, result.stdout) == (2, "")
    assert json.loads(result.stderr)["error"]["code"] == "invalid_arguments"


@pytest.mark.parametrize("missing", [True, False])
def test_profile_setup_error(installed_cli, tmp_path, missing):
    profile = tmp_path / "profile.json"
    if not missing:
        profile.write_text("{ broken", encoding="utf-8")
    result = installed_cli("inspect", "missing.png", "--json", profile=profile)
    assert (result.returncode, result.stdout) == (1, "")
    error = json.loads(result.stderr)["error"]
    assert error["code"] == "profile_error"
    assert len(result.stderr.splitlines()) == 1


@pytest.mark.parametrize(
    "damage", ["missing_ref", "truncated_ref", "flat_ref", "wrong_size", "duplicate_name"]
)
def test_invalid_profile_references(installed_cli, software_cases, tmp_path, damage):
    import shutil

    import cv2
    import numpy as np

    shutil.copytree(software_cases["profile"].parent / "templates", tmp_path / "templates")
    profile = tmp_path / "profile.json"
    metadata = json.loads(software_cases["profile"].read_text(encoding="utf-8"))
    reference = tmp_path / "templates" / "a.png"
    if damage == "missing_ref":
        reference.unlink()
    elif damage == "truncated_ref":
        encoded = reference.read_bytes()
        reference.write_bytes(encoded[:len(encoded) // 2])
    elif damage == "flat_ref":
        assert cv2.imwrite(str(reference), np.zeros((100, 160, 3), dtype=np.uint8))
    elif damage == "wrong_size":
        assert cv2.imwrite(str(reference), np.zeros((101, 160, 3), dtype=np.uint8))
    else:
        metadata["catalog"][1]["name"] = "marker a"
    profile.write_text(json.dumps(metadata), encoding="utf-8")
    result = installed_cli("inspect", software_cases["match"], "--json", profile=profile)
    assert (result.returncode, result.stdout) == (1, "")
    assert json.loads(result.stderr)["error"]["code"] == "profile_error"


@pytest.mark.parametrize("evidence", ["champion_tie", "empty_conflict"])
def test_conflicting_templates_stay_unknown(installed_cli, software_cases, tmp_path, evidence):
    import shutil

    shutil.copytree(software_cases["profile"].parent / "templates", tmp_path / "templates")
    profile = tmp_path / "profile.json"
    metadata = json.loads(software_cases["profile"].read_text(encoding="utf-8"))
    if evidence == "champion_tie":
        metadata["catalog"][1]["reference_crops"].append("templates/a.png")
    else:
        metadata["empty_references"].append("templates/a.png")
    profile.write_text(json.dumps(metadata), encoding="utf-8")
    result = installed_cli("inspect", software_cases["match"], "--json", profile=profile)
    assert (result.returncode, result.stderr) == (0, "")
    slots = json.loads(result.stdout)["slots"]
    for index in (0, 3):
        assert (slots[index]["state"], slots[index]["name"]) == ("unknown", None)
