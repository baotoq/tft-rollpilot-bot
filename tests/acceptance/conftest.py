import hashlib
import json
import os
from pathlib import Path
import re

import pytest

from rollpilot.domain import Slot, box_fits, validate_boxes

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(os.environ.get("ROLLPILOT_FIXTURES", ROOT / "tests" / "fixtures")).resolve()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def relative_file(root, name):
    path = (root / name).resolve()
    assert path.is_relative_to(root.resolve()), name
    return path


@pytest.fixture(scope="session")
def profile_metadata():
    path = Path(os.environ.get(
        "ROLLPILOT_PROFILE", ROOT / "src/rollpilot/resources/profile.json"
    )).resolve()
    if not path.is_file():
        pytest.skip("No frozen TFT recognition profile is available.")
    return path, read_json(path)


@pytest.fixture(scope="session")
def acceptance_cases(profile_metadata):
    profile_path, profile = profile_metadata
    path = FIXTURES / "acceptance" / "manifest.json"
    calibration_path = FIXTURES / "calibration" / "manifest.json"
    if not path.is_file() or not calibration_path.is_file():
        pytest.skip("The real TFT calibration or held-out acceptance manifest is absent.")
    manifest = read_json(path)
    calibration = read_json(calibration_path)
    baseline = manifest["baseline"]
    assert baseline["profile_digest"] == digest(profile_path)
    for field in ("profile_id", "release", "set", "locale"):
        assert baseline[field] == profile[field]
    assert baseline["locale"] == "en"
    assert baseline["resolution"] == [profile["width"], profile["height"]] == [1280, 720]
    assert baseline["catalog"] == [entry["name"] for entry in profile["catalog"]]
    assert baseline["labeling_convention"].strip()

    references = {anchor["reference"] for anchor in profile["anchors"]}
    references.update(profile["empty_references"])
    for entry in profile["catalog"]:
        references.update(entry["reference_crops"])
    assert baseline["reference_digests"] == {
        filename: digest(relative_file(profile_path.parent, filename)) for filename in references
    }

    for field in ("release", "set", "locale", "resolution", "catalog"):
        assert calibration[field] == baseline[field]
    sessions = {session["id"]: session["role"] for session in calibration["sessions"]}
    assert len(sessions) == len(calibration["sessions"])
    assert set(sessions.values()) == {"reference", "tuning"}
    calibration_digests = set()
    sampled_sessions = set()
    for image in calibration["images"]:
        assert image["session_id"] in sessions
        sampled_sessions.add(image["session_id"])
        file_digest = digest(relative_file(calibration_path.parent, image["path"]))
        assert image["sha256"] == file_digest
        assert file_digest not in calibration_digests
        calibration_digests.add(file_digest)
    assert sampled_sessions == sessions.keys()

    shops = manifest["shops"]
    assert len(shops) >= 30
    shop_digests = set()
    case_ids = set()
    for shop in shops:
        assert re.fullmatch(r"[A-Za-z0-9_-]+", shop["id"]) and shop["id"] not in case_ids, shop
        case_ids.add(shop["id"])
        assert shop["session_id"] and shop["session_id"] not in sessions, shop["id"]
        image = relative_file(path.parent, shop["path"])
        assert image.suffix.lower() == ".png"
        with image.open("rb") as stream:
            assert stream.read(8) == b"\x89PNG\r\n\x1a\n"
        file_digest = digest(image)
        assert file_digest == shop["sha256"], shop["id"]
        assert file_digest not in calibration_digests | shop_digests, shop["id"]
        shop_digests.add(file_digest)
        slots = [Slot(**{**slot, "box": tuple(slot["box"])}) for slot in shop["slots"]]
        validate_boxes(tuple(slot.box for slot in slots), 1280, 720)
        assert [slot.index for slot in slots] == [1, 2, 3, 4, 5]
        for slot in slots:
            assert slot.name is None or slot.name in baseline["catalog"]
        assert isinstance(shop["targets"], list) and shop["targets"]
        assert all(isinstance(t, str) and t.strip() and not t.startswith("-") for t in shop["targets"])
        shop["image"] = image
    for error in manifest["errors"]:
        assert re.fullmatch(r"[A-Za-z0-9_-]+", error["id"]) and error["id"] not in case_ids, error
        assert error["args"][0] in {"inspect", "recommend"}
        assert len(error["args"]) % 2 == 1
        assert all(option == "--target" for option in error["args"][1::2])
        case_ids.add(error["id"])
        error["image"] = relative_file(path.parent, error["path"])
    return baseline, manifest


@pytest.fixture(scope="session")
def evidence_dir(acceptance_cases):
    directory = Path(os.environ.get("ROLLPILOT_EVIDENCE", ROOT / "reports" / "generated"))
    directory.mkdir(parents=True, exist_ok=True)
    return directory


@pytest.fixture
def position_matches_label():
    def compare(actual, expected, labels):
        box = actual.get("box")
        if (
            actual.get("index") != expected["index"]
            or not isinstance(box, (list, tuple))
            or not box_fits(box, 1280, 720)
        ):
            return False
        x, y, width, height = box
        label_x, label_y, label_width, label_height = expected["box"]
        if not (
            x <= label_x and label_x + label_width <= x + width
            and y <= label_y and label_y + label_height <= y + height
        ):
            return False

        for other in labels:
            if other["index"] == expected["index"]:
                continue
            other_x, other_y, other_width, other_height = other["box"]
            if (
                max(x, other_x) < min(x + width, other_x + other_width)
                and max(y, other_y) < min(y + height, other_y + other_height)
            ):
                return False
        return True

    return compare
