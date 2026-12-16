"""Prepare a local RollPilot demo from pinned public TFT Mobile guide images."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import urlopen

import cv2
import numpy as np


BASE = "https://cdn-www.bluestacks.com/bs-images/"
SOURCES = {
    "comps": (
        "Teamfight-Tactics_Best-Comps_EN_3.jpg",
        "84e753b340e2c8dacee1ca5a3893aa86492f9ce8f3eb4ba812309daa88dde6d2",
    ),
    "beginner": (
        "Teamfight-Tactics_Beginners-Guide_EN_4.jpg",
        "dff997e3c5668b4a8858dd276639ef66572ee9334f6861d3a952add167981134",
    ),
    "shop-closed": (
        "Teamfight-Tactics_Beginners-Guide_EN_3.jpg",
        "0d05ac98697311eef82ea2f9551618d7a1f1f00473029cc03652091b74116b30",
    ),
}
# BlueStacks wrapper boundaries and manually reviewed slot edges in guide pixels.
LEFT, TOP, RIGHT, BOTTOM = 3, 42, 1499, 884
WIDTH, HEIGHT = 1280, 720
SLOTS = [(x, 62, 257, 307) for x in (191, 451, 711, 971, 1231)]
ANCHORS = [(31, 72, 112, 44), (1199, 402, 23, 21)]
CHAMPIONS = {
    "Fiora": ("comps", 2),
    "Graves": ("comps", 1),
    "Leona": ("comps", 4),
    "Malphite": ("beginner", 2),
    "Zoe": ("comps", 3),
}


def normalize(source, name, output):
    filename, digest = source
    cached = output / f"{name}.jpg"
    if cached.exists():
        encoded = cached.read_bytes()
    else:
        with urlopen(BASE + filename, timeout=20) as response:
            encoded = response.read()
    if sha256(encoded).hexdigest() != digest:
        raise ValueError(f"Public image {filename} has changed. Review it before updating the demo.")
    raster = cv2.imdecode(np.frombuffer(encoded, dtype=np.uint8), cv2.IMREAD_COLOR)
    if raster is None or raster.shape[:2] != (886, 1562):
        raise ValueError(f"Unexpected dimensions for {filename}.")
    cached.write_bytes(encoded)
    return cv2.resize(raster[TOP:BOTTOM, LEFT:RIGHT], (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)


def normalized_box(box):
    x, y, width, height = box
    return (
        round((x - LEFT) * WIDTH / (RIGHT - LEFT)),
        round((y - TOP) * HEIGHT / (BOTTOM - TOP)),
        round(width * WIDTH / (RIGHT - LEFT)),
        round(height * HEIGHT / (BOTTOM - TOP)),
    )


def save_png(path, raster):
    if not cv2.imwrite(str(path), raster):
        raise OSError(f"Could not write {path}.")


def save_reference(output, filename, raster, box):
    x, y, width, height = box
    reference = f"templates/{filename}.png"
    save_png(output / reference, raster[y:y + height, x:x + width])
    return reference


def prepare_demo(output):
    (output / "templates").mkdir(parents=True, exist_ok=True)
    images = {name: normalize(source, name, output) for name, source in SOURCES.items()}
    for name, raster in images.items():
        save_png(output / f"{name}.png", raster)

    slots = [normalized_box(box) for box in SLOTS]
    anchors = [normalized_box(box) for box in ANCHORS]
    catalog = [
        {
            "name": name,
            "reference_crops": [
                save_reference(output, name.lower(), images[source], slots[position - 1])
            ],
        }
        for name, (source, position) in CHAMPIONS.items()
    ]
    profile = {
        "profile_id": "public-galaxies-bluestacks-en",
        "release": "10.7 assumed from guide context",
        "set": "Galaxies (Set 3)",
        "locale": "en",
        "width": WIDTH,
        "height": HEIGHT,
        "catalog": catalog,
        "anchors": [
            {
                "reference": save_reference(output, f"anchor-{index}", images["comps"], box),
                "origin": box[:2],
            }
            for index, box in enumerate(anchors, start=1)
        ],
        "search_bounds": [(x - 6, y - 6, w + 12, h + 12) for x, y, w, h in anchors],
        "reference_boxes": slots,
        "visibility_regions": [(65, 70, 90, 75), (130, 145, 80, 65)],
        "score_limits": {
            "anchor": 0.85, "champion": 0.85, "empty": 0.90,
            "visibility": 0.80, "min_detail": 6,
        },
        "margin_limits": {"champion": 0.10},
        "geometry_limits": {"max_anchor_delta": 2},
        "empty_references": [
            save_reference(output, "empty", images["beginner"], slots[0]),
        ],
    }
    (output / "profile.json").write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("reports/generated/public-shop"))
    prepare_demo(parser.parse_args().output)
