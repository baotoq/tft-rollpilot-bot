"""Profile loading, original-raster shop localization, and conservative recognition."""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from importlib.resources.abc import Traversable
from io import BytesIO
import json
from pathlib import Path, PurePosixPath

from PIL import Image
import cv2
import numpy as np
from numpy.typing import NDArray

from .domain import (
    Anchor,
    HEIGHT,
    WIDTH,
    Box,
    CatalogEntry,
    GeometryLimits,
    MarginLimits,
    RecognitionProfile,
    RollPilotError,
    ScoreLimits,
    Screenshot,
    Shop,
    Slot,
    SlotState,
    box_fits,
    validate_boxes,
)

from .files import MAX_METADATA, digest, read_file, unique_object

type Raster = NDArray[np.uint8]

_DECODE_FLAGS = cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION


@dataclass(frozen=True, slots=True)
class VisionProfile:
    metadata: RecognitionProfile
    anchors: tuple[Raster, ...]
    champion_references: tuple[tuple[Raster, ...], ...]
    empty_references: tuple[Raster, ...]


def _array(value: object) -> list:
    if not isinstance(value, list):
        raise ValueError("Expected an array in the profile.")
    return value


def _read(source: Traversable, limit: int) -> bytes:
    if isinstance(source, Path):
        return read_file(source, limit=limit)
    with source.open("rb") as handle:
        result = handle.read(limit + 1)
    if len(result) > limit:
        raise ValueError("Packaged resource exceeds size limit.")
    return result


def _metadata(data: bytes) -> RecognitionProfile:
    raw = json.loads(data.decode("utf-8"), object_pairs_hook=unique_object)
    if not isinstance(raw, dict):
        raise ValueError("The profile must contain a JSON object.")
    raw["catalog"] = tuple(
        CatalogEntry(name=entry["name"], reference_crops=tuple(_array(entry["reference_crops"])))
        for entry in _array(raw["catalog"])
    )
    raw["anchors"] = tuple(
        Anchor(reference=anchor["reference"], origin=tuple(_array(anchor["origin"])))
        for anchor in _array(raw["anchors"])
    )
    for field in ("search_bounds", "reference_boxes", "visibility_regions"):
        raw[field] = tuple(tuple(_array(box)) for box in _array(raw[field]))
    raw["score_limits"] = ScoreLimits(**raw["score_limits"])
    raw["margin_limits"] = MarginLimits(**raw["margin_limits"])
    raw["geometry_limits"] = GeometryLimits(**raw["geometry_limits"])
    raw["empty_references"] = tuple(_array(raw["empty_references"]))
    return RecognitionProfile(**raw)


def _decode(data: bytes) -> Raster | None:
    if not data:
        return None
    # Probe the encoded dimensions before handing bytes to a native decoder.
    # Restrict the input formats; do not enable network-capable image plugins.
    try:
        with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as header:
            if header.width * header.height > 4096 * 2160 or getattr(header, "is_animated", False):
                raise ValueError("Outside the supported still-image limits.")
            dimensions = header.size
            header.verify()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValueError("Invalid PNG/JPEG image.") from error
    result = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), _DECODE_FLAGS)
    if result is not None and result.shape[1::-1] != dimensions:
        raise ValueError("Inconsistent raster dimensions.")
    return result


def _detail(image: Raster) -> float:
    _, deviations = cv2.meanStdDev(image)
    return float(deviations.max())


def _crop(image: Raster, box: Box) -> Raster:
    x, y, width, height = box
    return image[y:y + height, x:x + width]


def _relative_ref(root: Traversable, reference: str) -> Traversable:
    if not isinstance(reference, str) or "\\" in reference:
        raise ValueError("References must be relative paths using forward slashes.")
    path = PurePosixPath(reference)
    if not path.parts or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"Invalid relative reference path {reference!r}.")
    candidate = root.joinpath(*path.parts)
    if isinstance(candidate, Path) and isinstance(root, Path):
        if not candidate.resolve().is_relative_to(root.resolve()):
            raise ValueError("Reference lies outside its profile directory.")
    return candidate


def _reference(root: Traversable, name: str, digests: dict[str, str]) -> Raster:
    encoded = _read(_relative_ref(root, name), 3 * 1024 * 1024)
    digests[name] = digest(encoded)
    image = _decode(encoded)
    if image is None or min(image.shape[:2]) < 2 or _detail(image) == 0:
        raise ValueError(f"Reference {name!r} must be readable and textured.")
    image.setflags(write=False)
    return image


def _intersection(left: Box, right: Box) -> bool:
    lx, ly, lw, lh = left
    rx, ry, rw, rh = right
    return max(lx, rx) < min(lx + lw, rx + rw) and max(ly, ry) < min(ly + lh, ry + rh)


def _validate_anchors(profile: RecognitionProfile, anchors: tuple[Raster, ...]) -> None:
    boxes = []
    for anchor, bounds, raster in zip(profile.anchors, profile.search_bounds, anchors, strict=True):
        height, width = raster.shape[:2]
        if len(anchor.origin) != 2 or any(type(value) is not int for value in anchor.origin):
            raise ValueError("Reference anchor origin must be an integer pixel pair.")
        x, y = anchor.origin
        search_x, search_y, search_width, search_height = bounds
        if not box_fits((x - search_x, y - search_y, width, height), search_width, search_height):
            raise ValueError("Reference anchor must fit inside its search window.")
        box = (x, y, width, height)
        if any(_intersection(box, slot) for slot in profile.reference_boxes):
            raise ValueError("Reference anchors must be outside the shop cards.")
        boxes.append(box)
    if _intersection(*boxes):
        raise ValueError("Frame anchor references must cover distinct regions.")


def _validate_card_refs(profile: RecognitionProfile, references: tuple[Raster, ...]) -> None:
    height, width = references[0].shape[:2]
    if any(image.shape[:2] != (height, width) for image in references):
        raise ValueError("Card references must all have matching dimensions.")
    if any(width > box[2] or height > box[3] for box in profile.reference_boxes):
        raise ValueError("Card references must fit inside all five slots.")
    if any(not box_fits(region, width, height) for region in profile.visibility_regions):
        raise ValueError("Visibility regions must fit inside the card references.")
    if any(_detail(_crop(image, region)) == 0
           for image in references for region in profile.visibility_regions):
        raise ValueError("Every visibility region must have detail in each card reference.")


def load_profile(path: Path | None = None, *, require_lock: bool = False) -> VisionProfile:
    if path is None:
        root = files("rollpilot").joinpath("resources")
        document = root.joinpath("profile.json")
    else:
        root, document = path.parent, path
    try:
        metadata = _read(document, MAX_METADATA)
        profile = _metadata(metadata)
        references = sum(len(item.reference_crops) for item in profile.catalog)
        if references + len(profile.empty_references) > 512 or len(profile.visibility_regions) > 16:
            raise ValueError("Profile exceeds reference or visibility region budget.")
        used = 0
        digests = {}

        def read_ref(name: str) -> Raster:
            nonlocal used
            raster = _reference(root, name, digests)
            used += raster.nbytes
            if used > 128 * 1024 * 1024:
                raise ValueError("Decoded profile exceeds memory budget.")
            return raster

        anchors = tuple(read_ref(anchor.reference) for anchor in profile.anchors)
        _validate_anchors(profile, anchors)
        champions = tuple(
            tuple(read_ref(name) for name in entry.reference_crops)
            for entry in profile.catalog
        )
        empties = tuple(read_ref(name) for name in profile.empty_references)
        cards = tuple(image for group in champions for image in group) + empties
        _validate_card_refs(profile, cards)
        lock = root.joinpath(f"{Path(document.name).stem}.lock.json")
        if require_lock or lock.is_file() or (isinstance(lock, Path) and lock.is_symlink()):
            pinned = json.loads(_read(lock, MAX_METADATA).decode("utf-8"), object_pairs_hook=unique_object)
            if pinned != {"profile_digest": digest(metadata), "reference_digests": digests}:
                raise ValueError("Profile or reference digests do not match the lock.")
    except (
        OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
        RecursionError, cv2.error,
    ) as error:
        raise RollPilotError(
            "profile_error", f"Cannot load recognition profile {str(document)!r}. {error}", status=1
        ) from error
    return VisionProfile(profile, anchors, champions, empties)


def read_screenshot(image: str) -> tuple[Screenshot, Raster, str]:
    try:
        content = read_file(Path(image))
        raster = _decode(content)
    except (OSError, ValueError, cv2.error) as error:
        raise RollPilotError("unreadable_image", f"Cannot read screenshot {image!r}.") from error
    if raster is None:
        raise RollPilotError("unreadable_image", f"Cannot read screenshot {image!r}.")
    height, width = raster.shape[:2]
    if (width, height) != (WIDTH, HEIGHT):
        raise RollPilotError(
            "wrong_resolution",
            f"Screenshot is {width} × {height} px. Expected {WIDTH} × {HEIGHT} px.",
        )
    return Screenshot(image, width, height), raster, digest(content)


def _best_peak(image: Raster, reference: Raster) -> tuple[float, tuple[int, int]] | None:
    scores = cv2.matchTemplate(image, reference, cv2.TM_CCOEFF_NORMED)
    finite = np.isfinite(scores)
    if not finite.any():
        return None
    scores[~finite] = -np.inf
    _, score, _, point = cv2.minMaxLoc(scores)
    height, width = reference.shape[:2]
    if _detail(_crop(image, (*point, width, height))) == 0:
        return None
    return score, point


def _locate(raster: Raster, loaded: VisionProfile) -> tuple[Box, ...]:
    profile = loaded.metadata
    offsets = []
    missing = "Could not verify the shop frame or the five slot positions."
    for anchor, bounds, reference in zip(
        profile.anchors, profile.search_bounds, loaded.anchors, strict=True
    ):
        peak = _best_peak(_crop(raster, bounds), reference)
        if peak is None or peak[0] < profile.score_limits.anchor:
            raise RollPilotError("shop_not_found", missing)
        _, (found_x, found_y) = peak
        offsets.append((bounds[0] + found_x - anchor.origin[0], bounds[1] + found_y - anchor.origin[1]))
    (dx, dy), (other_dx, other_dy) = offsets
    if max(abs(dx - other_dx), abs(dy - other_dy)) > profile.geometry_limits.max_anchor_delta:
        raise RollPilotError("shop_not_found", missing)
    boxes = tuple((x + dx, y + dy, width, height) for x, y, width, height in profile.reference_boxes)
    try:
        validate_boxes(boxes, profile.width, profile.height)
    except ValueError as error:
        raise RollPilotError("shop_not_found", missing) from error
    return boxes


def _score(image: Raster, reference: Raster) -> float:
    score = float(cv2.matchTemplate(image, reference, cv2.TM_CCOEFF_NORMED)[0, 0])
    return score if np.isfinite(score) else -np.inf


def _visible(
    regions: tuple[Box, ...],
    patches: tuple[Raster, ...],
    reference: Raster,
    threshold: float,
) -> bool:
    return all(
        _score(patch, _crop(reference, region)) >= threshold
        for region, patch in zip(regions, patches, strict=True)
    )


def _classify(card: Raster, loaded: VisionProfile) -> tuple[SlotState, str | None]:
    profile = loaded.metadata
    regions = profile.visibility_regions
    limits = profile.score_limits
    patches = tuple(_crop(card, region) for region in regions)
    if any(_detail(patch) < limits.min_detail for patch in patches):
        return "unknown", None

    height, width = loaded.empty_references[0].shape[:2]
    card = card[:height, :width]
    champions = [
        [(_score(card, reference), reference) for reference in references]
        for references in loaded.champion_references
    ]
    best_scores = [max(score for score, _ in references) for references in champions]
    ranking = sorted(range(len(best_scores)), key=best_scores.__getitem__, reverse=True)
    winner = ranking[0]
    best_other = best_scores[ranking[1]] if len(ranking) > 1 else -np.inf

    empty_evidence = any(
        _score(card, reference) >= limits.empty
        and _visible(regions, patches, reference, limits.visibility)
        for reference in loaded.empty_references
    )
    if empty_evidence:
        champion_evidence = any(
            score >= limits.champion and _visible(regions, patches, reference, limits.visibility)
            for references in champions for score, reference in references
        )
        return ("unknown", None) if champion_evidence else ("empty", None)

    for score, reference in champions[winner]:
        if (
            score >= limits.champion
            and score > best_other
            and score - best_other >= profile.margin_limits.champion
            and _visible(regions, patches, reference, limits.visibility)
        ):
            return "champion", profile.catalog[winner].name
    return "unknown", None


def inspect_image(image: str, profile: VisionProfile) -> Shop:
    return inspect_frame(image, profile)[0]


def inspect_frame(image: str, profile: VisionProfile) -> tuple[Shop, Raster, str]:
    screenshot, raster, sha = read_screenshot(image)
    boxes = _locate(raster, profile)
    slots = []
    for index, box in enumerate(boxes, start=1):
        state, name = _classify(_crop(raster, box), profile)
        slots.append(Slot(index, box, state, name))
    return Shop(screenshot, tuple(slots), profile.metadata), raster, sha
