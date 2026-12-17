"""Fail-closed private release review. This command cannot publish a build."""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime
import json
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

from rollpilot.decision import decide, validate_targets
from rollpilot.domain import RollPilotError, Slot, validate_boxes
from rollpilot.files import digest, read_file, read_json
from rollpilot.vision import _relative_ref, inspect_image, load_profile, read_screenshot

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("baseline", "SC-001", "SC-002", "SC-003", "SC-004", "SC-005", "publication")
ERRORS = (ValueError, TypeError, KeyError, OSError, AttributeError, IndexError,
          RecursionError, RollPilotError, OverflowError)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def png(root, item, fingerprints):
    path = _relative_ref(root, item["path"])
    require(path.suffix.lower() == ".png" and read_file(path).startswith(b"\x89PNG\r\n\x1a\n"),
            "An original PNG is required.")
    _, pixels, actual = read_screenshot(str(path))
    require(actual == item["sha256"], "A capture digest changed.")
    # A re-encoded copy, including metadata-only changes, is not an independent case.
    identity = digest(pixels.tobytes())
    require(identity not in fingerprints, "Repeated pixels within or across capture sets.")
    fingerprints.add(identity)
    return path


def first_use(participants):
    require(isinstance(participants, list) and len(participants) == 5,
            "Need five uncoached first-time reviewers.")
    ids = set()
    passed = 0
    expected = {"match": [1, 4], "known": [1, 2, 3, 4, 5], "uncertain": [2]}
    for participant in participants:
        key = participant["id"].strip()
        require(key and key not in ids and participant["first_use_uncoached"] is True,
                "Each participant must be distinct and uncoached.")
        ids.add(key)
        responses = participant["responses"]
        require(set(responses) == set(expected), "Record the three scenarios per participant.")
        passed += all(
            responses[name]["slots"] == positions
            and responses[name]["explanation"].strip()
            and responses[name]["reason_verified"] is True
            for name, positions in expected.items()
        )
    require(passed >= 4, "Fewer than four of five reviewers passed all scenarios.")


def verify_device(device, fixtures, profile, fingerprints, records):
    for field in ("model", "android_version", "display"):
        require(device[field].strip(), f"Missing Android {field}.")
    require(device["resolution"] == [1280, 720] and device["locale"] == "en" and
            device["release"] == profile.metadata.release and device["set"] == profile.metadata.set,
            "Android configuration differs from frozen baseline.")
    require(isinstance(device["captures"], list) and len(device["captures"]) >= 3,
            "Three fresh, independently labeled Android captures required.")
    ids = set()
    catalog = {entry.name for entry in profile.metadata.catalog}
    offline_at = datetime.fromisoformat(records["offline_verified_at"])
    require(offline_at.tzinfo is not None, "Use a timestamp with a time zone.")
    for item in device["captures"]:
        require(item["id"] and item["id"] not in ids, "Repeated capture identifier.")
        ids.add(item["id"])
        at = datetime.fromisoformat(item["captured_at"])
        require(offline_at < at <= datetime.now(offline_at.tzinfo), "Capture must follow offline acceptance.")
        original = png(fixtures / "android", item, fingerprints)
        labels = tuple(Slot(**{**slot, "box": tuple(slot["box"])}) for slot in item["slots"])
        validate_boxes(tuple(s.box for s in labels), 1280, 720)
        actual = inspect_image(str(original), profile)
        require(labels == actual.slots, "Android labels or ordered boxes differ.")
        targets = validate_targets(item["targets"], catalog)
        decision = asdict(decide(actual.slots, targets.canonical))
        require(decision["outcome"] == item["expected"]["outcome"] and
                list(decision["related_slots"]) == item["expected"]["related_slots"] and
                item["manually_verified"] is True, "Android comparison incomplete.")


def exercise_contract(profile, fixtures, output):
    """Run fresh tests and reject skips; old JSON files cannot turn the check green."""
    env = os.environ.copy()
    for key in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PYTHONOPTIMIZE"):
        env.pop(key, None)
    env.update(ROLLPILOT_PROFILE=str(profile), ROLLPILOT_FIXTURES=str(fixtures),
               ROLLPILOT_EVIDENCE=str(output), PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--junitxml", str(output / "checks.xml"),
         "tests/unit", "tests/contract", "tests/acceptance"],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=1200, check=False,
    )
    (output / "checks.log").write_text(result.stdout, encoding="utf-8")
    require(result.returncode == 0, "Release tests failed. Inspect the private checks.log.")
    xml = ET.parse(output / "checks.xml")
    cases = xml.findall(".//testcase")
    required = {"test_saved_image_slots", "test_recommendation_errors_and_direct_cases",
                "test_saved_image_recommendations_and_latency"}
    require(required <= {case.get("name") for case in cases}, "Missing acceptance test.")
    require(not any(c.find(tag) is not None for c in cases for tag in ("skipped", "error", "failure")),
            "Release checks cannot be skipped.")


def check(profile_path, fixtures, verification, output):
    result = {key: {"passed": False, "detail": "Blocked by an earlier gate."} for key in KEYS}
    report = {"status": "blocked", "gates": result, "shops": 0, "published": False}
    for key, path in (("profile", profile_path), ("calibration", fixtures / "calibration/manifest.json"),
                      ("acceptance", fixtures / "acceptance/manifest.json"), ("verification", verification)):
        if not path.is_file():
            report.setdefault("missing", []).append(key)
    if any(name in report.get("missing", []) for name in ("profile", "calibration", "acceptance")):
        result["baseline"]["detail"] = "Missing locked profile or separate calibration and acceptance inputs."
        return report
    gate = "baseline"
    try:
        profile = load_profile(profile_path, require_lock=True)
        meta = profile.metadata
        fields = " ".join([meta.release, meta.set, meta.profile_id]).casefold()
        require(not any(word in fields for word in ("demo", "synthetic", "assumed", "bluestacks", "unknown", "software-check")),
                "Synthetic, assumption-based or demo profiles cannot be released.")
        calibration_path = fixtures / "calibration/manifest.json"
        acceptance_path = fixtures / "acceptance/manifest.json"
        calibration, acceptance = read_json(calibration_path), read_json(acceptance_path)
        report["shops"] = len(acceptance["shops"])
        require(report["shops"] >= 30, "Need at least 30 independently labeled shops.")
        fingerprints = set()
        for root, cases in ((calibration_path.parent, calibration["images"]),
                            (acceptance_path.parent, acceptance["shops"])):
            for item in cases:
                png(root, item, fingerprints)
        binding = {
            "profile_digest": digest(read_file(profile_path)),
            "calibration_digest": digest(read_file(calibration_path)),
            "acceptance_digest": digest(read_file(acceptance_path)),
            "source_digest": source_digest(),
        }
        report["binding"] = binding
        result[gate] = {"passed": True, "detail": "Pinned local baseline and distinct raster digests."}
        gate = "SC-001"
        output.mkdir(mode=0o700, parents=True, exist_ok=False)
        exercise_contract(profile_path, fixtures, output)
        for code, detail in (("SC-002", "Fresh decisions and negative cases passed."),
                             ("SC-003", "Fresh launch and latency criteria passed.")):
            result[code] = {"passed": True, "detail": detail}
        require(verification.is_file(), "Missing private overlay and provenance review.")
        records = read_json(verification)
        require(records["binding"] == binding, "Review does not match this source/profile/corpus.")
        require(all(records[k] is True for k in (
            "original_english_mobile_pngs", "permission_to_use", "labels_independent",
            "overlay_review_passed", "profile_calibrated_before_holdout",
        )), "Human provenance, consent or overlay verification incomplete.")
        result[gate] = {"passed": True, "detail": "Held-out checks and manual overlay review passed."}
        gate = "SC-004"
        first_use(records["participants"])
        result[gate] = {"passed": True, "detail": "First-use records meet 4/5 criteria."}
        gate = "SC-005"
        verify_device(records["android"], fixtures, profile, fingerprints, records)
        result[gate] = {"passed": True, "detail": "Fresh Android originals matched after offline validation."}
        gate = "publication"
        require(records["riot_registration_reference"].strip() and
                records["offline_scope_reviewed"] is True and records["maintainer_signoff"].strip(),
                "A maintainer must review public scope, Riot registration and release evidence.")
        result[gate] = {"passed": True, "detail": "Manual attestations recorded; no external verification."}
        report["status"] = "ready_for_manual_release_review"
    except ERRORS + (subprocess.TimeoutExpired, ET.ParseError) as error:
        result[gate]["detail"] = str(error) or type(error).__name__
    return report


def source_digest():
    from hashlib import sha256
    h = sha256()
    paths = [ROOT / "pyproject.toml", ROOT / "uv.lock", Path(__file__).resolve()]
    for root in (ROOT / "src/rollpilot", ROOT / "tests"):
        paths.extend(root.rglob("*.py"))
    for path in sorted(set(paths)):
        h.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        h.update(sha256(path.read_bytes()).digest())
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=Path(os.environ.get(
        "ROLLPILOT_PROFILE", ROOT / "src/rollpilot/resources/profile.json")))
    parser.add_argument("--fixtures", type=Path, default=ROOT / "tests/fixtures")
    parser.add_argument("--verification", type=Path, default=ROOT / "reports/verification.json")
    parser.add_argument("--evidence", type=Path, help="New private directory for fresh logs and overlays.")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        report = check(args.profile.resolve(), args.fixtures.resolve(), args.verification.resolve(),
                       (args.evidence or Path(tmp) / "run").resolve())
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("RollPilot release:", report["status"])
        if report.get("missing"):
            print("Missing:", ", ".join(report["missing"]))
        for name, record in report["gates"].items():
            print(f"{'PASS' if record['passed'] else 'HOLD'} {name}: {record['detail']}")
    return 0 if report["status"] == "ready_for_manual_release_review" else 1


if __name__ == "__main__":
    raise SystemExit(main())
