"""Image-independent records and validation for RollPilot."""

from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from typing import Literal

WIDTH, HEIGHT = 1280, 720
SLOT_COUNT = 5

type Box = tuple[int, int, int, int]
type SlotState = Literal["champion", "empty", "unknown"]


class RollPilotError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        status: int = 2,
        invalid_names: tuple[str, ...] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.invalid_names = invalid_names


def normalize_name(name: str) -> str:
    return name.strip().casefold()


def box_fits(box: Box, width: int, height: int) -> bool:
    if len(box) != 4 or any(type(value) is not int for value in box):
        return False
    x, y, box_width, box_height = box
    return (
        0 <= x and 0 < box_width <= width - x
        and 0 <= y and 0 < box_height <= height - y
    )


def validate_boxes(boxes: tuple[Box, ...], width: int, height: int) -> None:
    if len(boxes) != SLOT_COUNT or any(not box_fits(box, width, height) for box in boxes):
        raise ValueError("Expected five boxes inside the screenshot.")
    if any(left[0] + left[2] > right[0] for left, right in zip(boxes, boxes[1:])):
        raise ValueError("Slot boxes must be in screen order without horizontal overlap.")


@dataclass(frozen=True, slots=True)
class Screenshot:
    image: str
    width: int
    height: int


@dataclass(frozen=True, slots=True)
class Slot:
    index: int
    box: Box
    state: SlotState
    name: str | None

    def __post_init__(self) -> None:
        if type(self.index) is not int or not 1 <= self.index <= SLOT_COUNT:
            raise ValueError("Slot index must be an integer from 1 through 5.")
        if self.state not in ("champion", "empty", "unknown"):
            raise ValueError("Slot state must be champion, empty or unknown.")
        if self.state == "champion":
            if not isinstance(self.name, str) or not self.name or self.name != self.name.strip():
                raise ValueError("A champion slot must have a canonical name.")
        elif self.name is not None:
            raise ValueError("An empty or unknown slot cannot have a champion name.")


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    name: str
    reference_crops: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name or self.name != self.name.strip():
            raise ValueError("Catalog names must be nonempty and trimmed.")
        if not self.reference_crops:
            raise ValueError(f"Champion {self.name!r} needs at least one reference crop.")


@dataclass(frozen=True, slots=True)
class Anchor:
    reference: str
    origin: tuple[int, int]


@dataclass(frozen=True, slots=True)
class ScoreLimits:
    anchor: float
    champion: float
    empty: float
    visibility: float
    min_detail: float

    def __post_init__(self) -> None:
        for value in (self.anchor, self.champion, self.empty, self.visibility):
            if type(value) not in (float, int) or not isfinite(value) or not 0 < value <= 1:
                raise ValueError("Match score limits must be in (0, 1].")
        value = self.min_detail
        if type(value) not in (float, int) or not isfinite(value) or not 0 < value <= 127.5:
            raise ValueError("Visibility detail must be in (0, 127.5].")


@dataclass(frozen=True, slots=True)
class MarginLimits:
    champion: float

    def __post_init__(self) -> None:
        value = self.champion
        if type(value) not in (float, int) or not isfinite(value) or not 0 <= value <= 2:
            raise ValueError("Champion margin must be in [0, 2].")


@dataclass(frozen=True, slots=True)
class GeometryLimits:
    max_anchor_delta: int

    def __post_init__(self) -> None:
        if type(self.max_anchor_delta) is not int or not 0 <= self.max_anchor_delta < WIDTH:
            raise ValueError("Anchor displacement tolerance must be a nonnegative pixel count.")


@dataclass(frozen=True, slots=True)
class RecognitionProfile:
    profile_id: str
    release: str
    set: str
    locale: str
    width: int
    height: int
    catalog: tuple[CatalogEntry, ...]
    anchors: tuple[Anchor, ...]
    search_bounds: tuple[Box, ...]
    reference_boxes: tuple[Box, ...]
    visibility_regions: tuple[Box, ...]
    score_limits: ScoreLimits
    margin_limits: MarginLimits
    geometry_limits: GeometryLimits
    empty_references: tuple[str, ...]

    def __post_init__(self) -> None:
        if any(not isinstance(value, str) or not value.strip()
               for value in (self.profile_id, self.release, self.set)):
            raise ValueError("Profile ID, release and set are required.")
        if self.locale != "en":
            raise ValueError("The profile must use English locale 'en'.")
        if type(self.width) is not int or type(self.height) is not int or (
            self.width, self.height
        ) != (WIDTH, HEIGHT):
            raise ValueError(f"The profile must use {WIDTH} × {HEIGHT} landscape screenshots.")
        names = tuple(normalize_name(entry.name) for entry in self.catalog)
        if not names or len(names) != len(set(names)):
            raise ValueError("The profile needs unique normalized catalog names.")
        if not self.empty_references:
            raise ValueError("The profile needs confirmed empty references.")
        if len(self.anchors) != 2 or len(self.search_bounds) != 2:
            raise ValueError("The profile needs two frame anchors and two search windows.")
        if any(not box_fits(box, self.width, self.height) for box in self.search_bounds):
            raise ValueError("Anchor search windows must fit inside the screenshot.")
        validate_boxes(self.reference_boxes, self.width, self.height)
        if len(set(self.visibility_regions)) < 2:
            raise ValueError("At least two distinct visibility regions are required.")


@dataclass(frozen=True, slots=True)
class Shop:
    screenshot: Screenshot
    slots: tuple[Slot, ...]
    profile: RecognitionProfile

    def __post_init__(self) -> None:
        validate_boxes(
            tuple(slot.box for slot in self.slots), self.screenshot.width, self.screenshot.height
        )
        if tuple(slot.index for slot in self.slots) != tuple(range(1, SLOT_COUNT + 1)):
            raise ValueError("Slot indices must run from 1 through 5 in screen order.")
        names = {entry.name for entry in self.profile.catalog}
        if any(slot.state == "champion" and slot.name not in names for slot in self.slots):
            raise ValueError("Recognized champions must use canonical names from the catalog.")
