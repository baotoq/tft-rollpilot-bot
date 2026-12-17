"""Turn explicitly labeled original reference frames into a local, locked profile."""
from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import tempfile

import cv2

from .domain import WIDTH, HEIGHT, RollPilotError, box_fits, validate_boxes
from .files import digest, read_file, read_json, write_new
from .vision import _relative_ref, load_profile, read_screenshot


@contextmanager
def new_directory(destination: Path):
    if destination.exists() or destination.is_symlink():
        raise RollPilotError("output_error", "Choose a new output directory.", status=1)
    try:
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".rollpilot-") as tmp:
            staging = Path(tmp)
            yield staging
            staging.rename(destination)
    except OSError as error:
        raise RollPilotError("output_error", "Cannot create the requested output.", status=1) from error


def _json(path: Path, payload: dict) -> None:
    write_new(path, (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def _png(path: Path, pixels) -> None:
    ok, encoded = cv2.imencode(".png", pixels)
    if not ok:
        raise ValueError("Could not encode reference.")
    write_new(path, encoded.tobytes())


def compile_profile(recipe_path: Path, destination: Path) -> dict:
    """Store crops only, never raw private captures. Labels must precede recognition."""
    try:
        recipe = read_json(recipe_path)
        with new_directory(destination) as tmp:
            return _compile(recipe, recipe_path.parent, tmp)
    except (ValueError, KeyError, TypeError, OSError, RuntimeError, RecursionError,
            IndexError, AttributeError, cv2.error, OverflowError) as error:
        raise RollPilotError("invalid_recipe", f"Cannot compile profile. {error}") from error


def _compile(recipe: dict, root: Path, output: Path) -> dict:
    boxes = tuple(tuple(b) for b in recipe.pop("reference_boxes"))
    validate_boxes(boxes, WIDTH, HEIGHT)
    if len({(w, h) for _, _, w, h in boxes}) != 1:
        raise ValueError("Use five equally sized reference boxes.")
    anchor_boxes = recipe.pop("anchor_boxes")
    if len(anchor_boxes) != 2 or any(not box_fits(box, WIDTH, HEIGHT) for box in anchor_boxes):
        raise ValueError("Two anchor boxes inside the frame are required.")
    frames = recipe.pop("reference_frames")
    if not isinstance(frames, list) or not 1 <= len(frames) <= 128:
        raise ValueError("Expected 1–128 reference frames.")
    entries: dict[str, list[str]] = {}
    empties: list[str] = []
    digests: dict[str, str] = {}
    sources: set[str] = set()
    anchors = []
    templates = output / "templates"
    templates.mkdir(mode=0o700)
    for number, frame in enumerate(frames):
        path = _relative_ref(root, frame["path"])
        if not isinstance(path, Path) or path.suffix.lower() != ".png":
            raise ValueError("Reference frames must be local PNGs.")
        _, screenshot, sha = read_screenshot(str(path))
        if not read_file(path).startswith(b"\x89PNG\r\n\x1a\n") or sha in sources:
            raise ValueError("Use distinct, original PNG captures.")
        sources.add(sha)

        def save(stem: str, box) -> str:
            x, y, w, h = box
            name = f"templates/{stem}.png"
            _png(output / name, screenshot[y:y + h, x:x + w])
            digests[name] = digest(read_file(output / name))
            return name

        if number == 0:
            for i, area in enumerate(anchor_boxes):
                anchors.append({"reference": save(f"anchor-{i}", area), "origin": area[:2]})
        labels = frame["labels"]
        if not isinstance(labels, list) or len(labels) != 5:
            raise ValueError("Label all five slots; use null for unverified content.")
        for i, (area, label) in enumerate(zip(boxes, labels, strict=True)):
            if label is None:
                continue
            if not isinstance(label, str) or not label.strip() or label != label.strip():
                raise ValueError("Label each slot with a name, @empty or null.")
            group = empties if label == "@empty" else entries.setdefault(label, [])
            group.append(save(f"card-{number:03d}-{i + 1}", area))
    if recipe.get("locale") != "en":
        raise ValueError("Only English captures are supported.")
    profile = {
        **recipe, "width": WIDTH, "height": HEIGHT, "reference_boxes": boxes,
        "anchors": anchors, "empty_references": empties,
        "catalog": [{"name": name, "reference_crops": paths} for name, paths in entries.items()],
    }
    _json(output / "profile.json", profile)
    lock = {"profile_digest": digest(read_file(output / "profile.json")), "reference_digests": digests}
    _json(output / "profile.lock.json", lock)
    _json(output / "sources.json", {"reference_frames": sorted(sources)})
    validated = load_profile(output / "profile.json", require_lock=True)
    return {"profile_id": validated.metadata.profile_id, "profile_digest": lock["profile_digest"],
            "champions": len(entries), "references": len(digests), "status": "candidate"}


def make_demo(directory: Path) -> None:
    """Deterministic drawn markers, not game screenshots, not release evidence."""
    import numpy as np

    with new_directory(directory) as tmp:
        boxes = [(96 + 221 * n, 288, 204, 168) for n in range(5)]
        frame = np.full((HEIGHT, WIDTH, 3), (36, 29, 21), np.uint8)
        for index, row in enumerate(frame):
            row[:, :] = (41 - index // 55, 31 - index // 60, 20 - index // 80)
        cv2.putText(frame, "ROLLPILOT     /     SYNTHETIC FIXTURE", (96, 114),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.64, (194, 210, 212), 1, cv2.LINE_AA)
        cv2.putText(frame, "Shop recognition lab", (94, 198), cv2.FONT_HERSHEY_SIMPLEX,
                    1.68, (237, 246, 245), 3, cv2.LINE_AA)
        cv2.putText(frame, "Five artificial markers. No game or device connected.", (96, 545),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.66, (188, 194, 183), 1, cv2.LINE_AA)
        anchors = [[93, 235, 40, 40], [1155, 235, 40, 40]]
        for n, (x, y, _, _) in enumerate(anchors):
            cv2.drawMarker(frame, (x + 20, y + 20), (167, 246, 130),
                           cv2.MARKER_DIAMOND if n else cv2.MARKER_STAR, 30, 4, cv2.LINE_AA)
        for pos, (x, y, w, h) in enumerate(boxes):
            card = frame[y:y+h, x:x+w]
            dark, light = [((58, 70, 39), (175, 241, 147)), ((69, 58, 38), (245, 204, 132)),
                           ((66, 56, 39), (141, 128, 108))][(0, 1, 2, 0, 1)[pos]]
            card[:] = dark
            if pos in (0, 3):
                cv2.polylines(card, [np.array([(102, 21), (158, 80), (102, 140), (46, 80)])],
                              True, light, 7, cv2.LINE_AA)
                cv2.circle(card, (102, 80), 23, light, -1, cv2.LINE_AA)
            elif pos in (1, 4):
                for radius in (28, 52):
                    cv2.circle(card, (102, 83), radius, light, 7, cv2.LINE_AA)
                cv2.line(card, (38, 121), (163, 42), light, 8, cv2.LINE_AA)
            else:
                cv2.rectangle(card, (39, 24), (165, 143), light, 3, cv2.LINE_AA)
                cv2.line(card, (68, 84), (136, 84), light, 6, cv2.LINE_AA)
        _png(tmp / "reference.png", frame)
        recipe = {
            "profile_id": "synthetic-shapes-en", "release": "Synthetic", "set": "Synthetic",
            "locale": "en", "reference_boxes": boxes, "anchor_boxes": anchors,
            "search_bounds": [[x-8, y-8, w+16, h+16] for x, y, w, h in anchors],
            "visibility_regions": [[25, 15, 76, 75], [102, 80, 78, 76]],
            "score_limits": {"anchor": 0.9, "champion": 0.9, "empty": 0.95,
                             "visibility": 0.85, "min_detail": 4},
            "margin_limits": {"champion": 0.1}, "geometry_limits": {"max_anchor_delta": 2},
            "reference_frames": [{"path": "reference.png",
                                  "labels": ["Prism", "Orbit", "@empty", None, None]}],
        }
        _json(tmp / "recipe.json", recipe)
        _compile(recipe, tmp, tmp)
        x, y, w, h = boxes[1]
        cv2.rectangle(frame, (x, y), (x+w-1, y+h-1), (56, 46, 35), -1)
        cv2.putText(frame, "?", (x+75, y+104), cv2.FONT_HERSHEY_SIMPLEX, 2, (89, 189, 249), 4,
                    cv2.LINE_AA)
        _png(tmp / "shop.png", frame)
