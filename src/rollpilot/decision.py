"""Target normalization and the image-independent reroll decision."""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from .domain import RollPilotError, Slot, normalize_name

type Outcome = Literal["stop", "reroll", "insufficient_information"]


@dataclass(frozen=True, slots=True)
class TargetList:
    raw: tuple[str, ...]
    canonical: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Recommendation:
    outcome: Outcome
    reason: str
    related_slots: tuple[int, ...]


def validate_targets(raw: Iterable[str], catalog: Iterable[str]) -> TargetList:
    entries = tuple(raw)
    if not entries:
        raise RollPilotError(
            "invalid_targets", "Supply at least one target using --target.", invalid_names=()
        )
    names = {normalize_name(name): name for name in catalog}
    keys = tuple(normalize_name(entry) for entry in entries)
    invalid = tuple(entry for entry, key in zip(entries, keys, strict=True) if key not in names)
    if invalid:
        diagnostic = ", ".join(repr(entry) for entry in invalid)
        raise RollPilotError(
            "invalid_targets", f"Invalid target names: {diagnostic}.", invalid_names=invalid
        )
    return TargetList(entries, tuple(dict.fromkeys(names[key] for key in keys)))


def _slot_phrase(indices: tuple[int, ...]) -> str:
    if len(indices) == 1:
        return f"slot {indices[0]}"
    leading = ", ".join(str(index) for index in indices[:-1])
    return f"slots {leading} and {indices[-1]}"


def decide(slots: Sequence[Slot], targets: Collection[str]) -> Recommendation:
    matches = tuple(slot.index for slot in slots if slot.state == "champion" and slot.name in targets)
    if matches:
        return Recommendation("stop", f"Target found in {_slot_phrase(matches)}.", matches)

    unknowns = tuple(slot.index for slot in slots if slot.state == "unknown")
    if unknowns:
        return Recommendation(
            "insufficient_information", f"Check {_slot_phrase(unknowns)} again.", unknowns
        )
    return Recommendation(
        "reroll", "Checked all five slots and found no target.", tuple(slot.index for slot in slots)
    )
