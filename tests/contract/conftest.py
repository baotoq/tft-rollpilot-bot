"""Temporary geometric images for software checks without a TFT calibration baseline."""

from functools import partial
import json

import cv2
import numpy as np
import pytest


BOXES = [(150 + index * 195, 550, 160, 100) for index in range(5)]
CHAMPIONS = ["Marker A", "Marker B"]


def write_png(path, image):
    assert cv2.imwrite(str(path), image)


@pytest.fixture(scope="session")
def software_cases(tmp_path_factory):
    root = tmp_path_factory.mktemp("synthetic")
    templates = root / "templates"
    templates.mkdir()
    rng = np.random.default_rng(7404)
    frames = [rng.integers(0, 256, (18, 24, 3), dtype=np.uint8) for _ in range(2)]
    cards = {
        name: rng.integers(0, 256, (100, 160, 3), dtype=np.uint8)
        for name in ("a", "b", "empty", "unfamiliar")
    }
    for name in ("a", "b", "empty"):
        write_png(templates / f"{name}.png", cards[name])
    origins = [(110, 520), (1080, 520)]
    for index, frame in enumerate(frames):
        write_png(templates / f"anchor-{index}.png", frame)

    profile = root / "profile.json"
    profile.write_text(json.dumps({
        "profile_id": "software-check-en",
        "release": "Synthetic",
        "set": "Synthetic",
        "locale": "en",
        "width": 1280,
        "height": 720,
        "catalog": [
            {"name": name, "reference_crops": [f"templates/{letter}.png"]}
            for name, letter in zip(CHAMPIONS, ("a", "b"), strict=True)
        ],
        "anchors": [
            {"reference": f"templates/anchor-{index}.png", "origin": origin}
            for index, origin in enumerate(origins)
        ],
        "search_bounds": [[x - 12, y - 12, 48, 42] for x, y in origins],
        "reference_boxes": BOXES,
        "visibility_regions": [[0, 0, 80, 50], [80, 50, 80, 50]],
        "score_limits": {
            "anchor": 0.9, "champion": 0.8, "empty": 0.85,
            "visibility": 0.8, "min_detail": 30,
        },
        "margin_limits": {"champion": 0.1},
        "geometry_limits": {"max_anchor_delta": 2},
        "empty_references": ["templates/empty.png"],
    }), encoding="utf-8")

    def shop(content, *, offset=(0, 0), second_anchor_shift=0):
        raster = np.zeros((720, 1280, 3), dtype=np.uint8)
        dx, dy = offset
        for index, ((origin_x, origin_y), frame) in enumerate(zip(origins, frames, strict=True)):
            x = origin_x + dx + (second_anchor_shift if index == 1 else 0)
            y = origin_y + dy
            height, width, _ = frame.shape
            raster[y:y + height, x:x + width] = frame
        for (x, y, width, height), name in zip(BOXES, content, strict=True):
            if name == "covered":
                card = cards["a"].copy()
                card[50:, 80:] = 0
            elif name == "blurred":
                card = cv2.GaussianBlur(cards["a"], (17, 17), 0)
            else:
                card = cards[name]
            raster[y + dy:y + dy + height, x + dx:x + dx + width] = card
        return raster

    images = {
        "match": shop(("a", "unfamiliar", "empty", "a", "b"), offset=(4, -3)),
        "known": shop(("b", "empty", "b", "empty", "b")),
        "uncertain": shop(("b", "covered", "empty", "blurred", "b")),
        "inconsistent": shop(("b", "empty", "b", "empty", "b"), second_anchor_shift=6),
        "no-shop": np.full((720, 1280, 3), 127, dtype=np.uint8),
        "wrong-size": np.zeros((719, 1280, 3), dtype=np.uint8),
    }
    for key, image in images.items():
        write_png(root / f"{key}.png", image)
    unreadable = root / "unreadable.bin"
    unreadable.write_bytes(b"not a PNG")
    truncated = root / "truncated.png"
    encoded = (root / "match.png").read_bytes()
    truncated.write_bytes(encoded[:len(encoded) // 2])
    return {"profile": profile, "truncated": truncated,
            **{name: root / f"{name}.png" for name in images},
            "unreadable": unreadable, "missing": root / "missing.png"}


@pytest.fixture
def cli(installed_cli, software_cases):
    return partial(installed_cli, profile=software_cases["profile"])
