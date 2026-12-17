"""Versioned synthetic Arena engine with event-keyed deterministic RNG streams."""
from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from hashlib import sha256
import json
from random import Random

from . import arena

RULES = "fictional-arena-v2"
ENTROPY = "sha256-event-v1"


@dataclass(frozen=True)
class Entropy:
    seed: int

    def key(self, purpose: str, round_: int, names: tuple[str, ...], draw: int) -> int:
        fields = [RULES, ENTROPY, self.seed, purpose, round_, names, draw]
        canonical = json.dumps(fields, ensure_ascii=True, separators=(",", ":")).encode("ascii")
        return int.from_bytes(sha256(canonical).digest(), "big")


class _Stream:
    """Expose only the random calls made by the original, frozen Arena policy."""

    def __init__(self, entropy: Entropy, purpose: str, round_: int, names: tuple[str, ...]):
        self.entropy, self.purpose, self.round_, self.names = entropy, purpose, round_, names
        self.draw = 0

    def _next(self, method: str) -> Random:
        key = self.entropy.key(f"{self.purpose}/{method}", self.round_, self.names, self.draw)
        self.draw += 1
        return Random(key)

    def choice(self, values):
        return self._next("choice").choice(values)

    def randrange(self, stop: int) -> int:
        return self._next("range").randrange(stop)


def _ordered(entrants: list[arena.Entrant], entropy: Entropy, purpose: str, round_: int) -> list[arena.Entrant]:
    return sorted(entrants, key=lambda e: (entropy.key(purpose, round_, (e.name,), 0), e.name))


def _pair_roster(remaining: list[arena.Entrant], entropy: Entropy, round_: int):
    paired = _ordered(remaining, entropy, "pair-order", round_)
    pairs = []
    for index in range(0, len(paired) - 1, 2):
        left, right = sorted((paired[index], paired[index + 1]), key=lambda e: e.name)
        pairs.append((left, right))
    return pairs, paired[-1].name if len(paired) % 2 else None


def simulate(*, seed: int, style: str, audit: bool = False) -> dict:
    """Complete a fictional tournament without reading, writing or viewing any source."""
    return _run(seed=seed, style=style, audit=audit, prepare_pilot=arena._prepare)


def _run(*, seed: int, style: str, audit: bool, prepare_pilot: Callable[..., dict]) -> dict:
    """Drain the same generator used by the local UI; keep legacy outputs intact."""
    rounds = []
    for row, final in _steps(seed=seed, style=style, audit=audit, prepare_pilot=prepare_pilot):
        rounds.append(row)
    return {
        "rules": RULES, "entropy": ENTROPY, "synthetic": True, "seed": seed, "style": style,
        "focus": "Pilot", "result": final["result"], "winner": final["winner"],
        "rounds": rounds, "standings": final["standings"],
    }


def steps(*, seed: int, style: str) -> Iterator[tuple[dict, dict | None]]:
    """Advance exactly one audited round per pull. Only the last pull has standings."""
    return _steps(seed=seed, style=style, audit=True, prepare_pilot=arena._prepare)


def _steps(*, seed: int, style: str, audit: bool,
           prepare_pilot: Callable[..., dict]) -> Iterator[tuple[dict, dict | None]]:
    """Only the Pilot's preparation can vary in a controlled experiment."""
    if type(seed) is not int or not 0 <= seed <= arena.MAX_SEED:
        raise ValueError(f"Seed must be an integer from 0 to {arena.MAX_SEED}.")
    if style not in arena.STYLES:
        raise ValueError("Choose forge, tempo, or expand.")
    entropy = Entropy(seed)
    focus = arena.Entrant("Pilot", style)
    entrants = [focus, *(arena.Entrant(name, rstyle) for name, rstyle in arena.RIVALS)]
    order = {e.name: i for i, e in enumerate(_ordered(entrants, entropy, "placement-order", 0))}
    elimination: dict[str, int] = {}
    strength: dict[str, int] = {}
    for number in range(1, arena.MAX_ROUNDS + 1):
        living = [e for e in entrants if e.vitality > 0]
        prepared = []
        for entrant in living:
            prepare = prepare_pilot if entrant is focus else arena._prepare
            stall = _Stream(entropy, "stall", number, (entrant.name,))
            prepared.append(prepare(entrant, stall, number, audit=audit and entrant is focus))
        strength.update({state["name"]: state["power"] for state in prepared})
        pairs, bye = _pair_roster(living, entropy, number)
        combats = [arena._duel(left, right, strength, number,
                               _Stream(entropy, "duel", number, (left.name, right.name)))
                   for left, right in pairs]
        for e in living:
            if not e.vitality:
                elimination[e.name] = number
        vitality = {e.name: e.vitality for e in entrants}
        remaining = sum(value > 0 for value in vitality.values())
        # All details are fresh scalar/list snapshots. A consumer cannot mutate
        # entrant, pairing, or placement state by changing a previously yielded row.
        row = {"round": number, "entrants": prepared, "combats": combats, "bye": bye,
               "vitality": vitality, "remaining": remaining}
        if remaining == 1 or number == arena.MAX_ROUNDS:
            break
        yield row, None

    def placement(e: arena.Entrant) -> tuple[int, int, int, int, int]:
        return (int(bool(e.vitality)), e.vitality or elimination[e.name],
                e.wins, strength[e.name], -order[e.name])

    standings = [
        {"place": place, "name": e.name, "style": e.style, "vitality": e.vitality,
         "power": strength[e.name], "wins": e.wins, "losses": e.defeats,
         "eliminated_in": elimination.get(e.name)}
        for place, e in enumerate(sorted(entrants, key=placement, reverse=True), 1)
    ]
    yield row, {"result": "last-standing" if remaining == 1 else "round-limit",
                "winner": standings[0]["name"], "standings": standings}
