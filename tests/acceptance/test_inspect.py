from collections import Counter
import json
import subprocess

import cv2

from rollpilot.domain import box_fits


def save_overlay(case, predicted, destination):
    image = cv2.imread(str(case["image"]), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
    assert image is not None and image.shape[:2] == (720, 1280)
    for slots, color, thickness in ((case["slots"], (255, 255, 0), 3), (predicted, (0, 0, 255), 1)):
        for slot in slots:
            if (
                not isinstance(slot["box"], (list, tuple))
                or not box_fits(slot["box"], 1280, 720)
            ):
                continue
            x, y, width, height = slot["box"]
            cv2.rectangle(image, (x, y), (x + width - 1, y + height - 1), color, thickness)
            cv2.putText(
                image, str(slot["index"]), (x + 5, y + 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, thickness,
            )
    assert cv2.imwrite(str(destination), image)


def test_saved_image_slots(
    acceptance_cases, installed_cli, evidence_dir, profile_metadata, position_matches_label
):
    baseline, manifest = acceptance_cases
    profile_path, _ = profile_metadata
    overlay_dir = evidence_dir / "overlays"
    overlay_dir.mkdir(exist_ok=True)
    totals, correct = Counter(), Counter()
    ordered_images = 0
    repeated_target_cases = 0
    rows = []
    for case in manifest["shops"]:
        observed = None
        diagnostic = None
        try:
            result = installed_cli("inspect", case["image"], "--json", profile=profile_path)
            if result.returncode == 0 and not result.stderr:
                observed = json.loads(result.stdout)
            else:
                diagnostic = {"exit": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        except (subprocess.TimeoutExpired, ValueError) as error:
            diagnostic = str(error)
        if not isinstance(observed, dict):
            observed = {}
        slots = observed.get("slots", [])
        if not isinstance(slots, list) or any(not isinstance(slot, dict) for slot in slots):
            slots = []
        correctly_ordered = (
            len(slots) == 5
            and observed.get("image") == str(case["image"])
            and [observed.get("width"), observed.get("height")] == baseline["resolution"]
            and observed.get("profile_id") == baseline["profile_id"]
            and "targets" not in observed and "recommendation" not in observed
        )
        verdicts = []
        for offset, expected in enumerate(case["slots"]):
            actual = slots[offset] if offset < len(slots) else {}
            state = expected["state"]
            position_ok = position_matches_label(actual, expected, case["slots"])
            label_ok = (actual.get("state"), actual.get("name")) == (state, expected["name"])
            totals[state] += 1
            correct[state] += label_ok
            correctly_ordered &= position_ok
            verdicts.append({
                "index": expected["index"], "position_ok": position_ok, "label_ok": label_ok,
                "coordinates_differ": actual.get("box") != expected["box"],
                "expected": expected, "observed": actual,
            })
        ordered_images += correctly_ordered
        if case["recommendation"]["outcome"] == "stop":
            targets = {target.strip().casefold() for target in case["targets"]}
            matches = Counter(
                slot["name"] for slot in case["slots"]
                if slot["name"] is not None and slot["name"].casefold() in targets
            )
            repeated_target_cases += any(count > 1 for count in matches.values())
        rows.append({"id": case["id"], "path": case["path"], "sha256": case["sha256"],
                     "diagnostic": diagnostic, "slots": verdicts})
        save_overlay(case, [slot for slot in slots if {"box", "index"} <= slot.keys()],
                     overlay_dir / f"{case['id']}.png")
    record = {
        "baseline": baseline, "images": len(manifest["shops"]), "ordered_images": ordered_images,
        "totals": totals, "correct": correct, "repeated_target_cases": repeated_target_cases,
        "cases": rows,
    }
    (evidence_dir / "inspect.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    assert repeated_target_cases >= 1
    assert all(totals[state] for state in ("champion", "empty", "unknown"))
    assert ordered_images == len(manifest["shops"])
    assert correct["champion"] / totals["champion"] >= 0.95
    assert correct["empty"] == totals["empty"]
    assert correct["unknown"] == totals["unknown"]
