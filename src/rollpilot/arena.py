"""Clockless eight-entrant fictional arena. No I/O and no interfaces to a game."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from random import Random

RULES = "fictional-arena-v1"
MAX_SEED = 2**32 - 1
MAX_ROUNDS = 12
START_VITALITY = 75
START_SHARDS = 5
MAX_CREW = 9
MAX_CAPACITY = 6


@dataclass(frozen=True)
class Unit:
    name: str
    faction: str
    price: int
    strength: int


# Original names/stats and a private arena economy. Nothing here models TFT data.
ROSTER = (
    Unit("Ashcoil", "Kiln", 2, 4), Unit("Brass Tern", "Kiln", 3, 6),
    Unit("Cinder Ox", "Kiln", 4, 9), Unit("Sun Bell", "Kiln", 5, 12),
    Unit("Bark Kite", "Canopy", 2, 4), Unit("Sap Lynx", "Canopy", 3, 6),
    Unit("Vine Crane", "Canopy", 4, 9), Unit("Root Atlas", "Canopy", 5, 12),
    Unit("Lumen Moth", "Spire", 2, 4), Unit("Hush Dial", "Spire", 3, 6),
    Unit("Star Loom", "Spire", 4, 9), Unit("Night Kiln", "Spire", 5, 12),
)


@dataclass(frozen=True)
class Style:
    name: str
    description: str
    reserve: int
    refreshes: int
    upgrade_bias: int
    expand_from: int


STYLES = {
    "forge": Style("Forge", "Invest in matching parts and fusing the crew you already have.", 6, 2, 4, 4),
    "tempo": Style("Tempo", "Trade savings for immediate strength when the crew falls behind.", 2, 1, 0, 2),
    "expand": Style("Expand", "Keep a reserve and open more crew positions for a stronger late round.", 9, 1, -1, 2),
}
RIVALS = (
    ("Copper", "tempo"), ("Mistral", "expand"), ("Slate", "forge"),
    ("Flint", "tempo"), ("Sable", "forge"), ("Glint", "expand"), ("Quartz", "tempo"),
)


@dataclass
class Entrant:
    name: str
    style: str
    vitality: int = START_VITALITY
    shards: int = START_SHARDS
    capacity: int = 2
    losses: int = 0
    wins: int = 0
    defeats: int = 0
    crew: dict[int, int] = field(default_factory=dict)


def _board(crew: dict[int, int], capacity: int) -> tuple[tuple[int, ...], int]:
    faction_count: Counter[str] = Counter()
    active: list[int] = []
    pool = sorted(crew)
    power = 0
    while pool and len(active) < capacity:
        def merit(index: int) -> tuple[int, int]:
            unit = ROSTER[index]
            return unit.strength + (4 if crew[index] == 2 else 0) + 2 * faction_count[unit.faction], -index

        selected = max(pool, key=merit)
        power += merit(selected)[0]
        active.append(selected)
        faction_count[ROSTER[selected].faction] += 1
        pool.remove(selected)
    return tuple(active), power


def _stall(rng: Random, capacity: int) -> list[int]:
    # Three independent synthetic draws. Expanding shifts the tier distribution.
    tiers = (*([0, 1, 1, 2] if capacity <= 3 else [1, 2, 2, 3]), *([3] if capacity >= 5 else [0]))
    return [rng.choice(tiers) + 4 * rng.randrange(3) for _ in range(3)]


def _prepare(entrant: Entrant, rng: Random, number: int, *, audit: bool = False,
             reserve_cap: int | None = None) -> dict:
    style = STYLES[entrant.style]
    opening = entrant.shards
    if audit:
        before_crew = [{"name": ROSTER[i].name, "copies": entrant.crew[i]} for i in sorted(entrant.crew)]
        draws: list[dict] = []
        opening_capacity = entrant.capacity
    reserve_bonus = min(3, opening // 12)
    recovery_bonus = int(entrant.losses >= 2)
    supply = 6 + reserve_bonus + recovery_bonus
    entrant.shards += supply
    under_pressure = entrant.vitality <= 30 or entrant.losses >= 2
    reserve = 0 if number == MAX_ROUNDS else (
        max(0, style.reserve - 5) if under_pressure else style.reserve
    )
    if reserve_cap is not None:  # An experiment may lower, never raise, the normal floor.
        reserve = min(reserve, max(0, reserve_cap))
    spent = dict(recruit=0, expand=0, refresh=0)
    recruits = fusions = refreshes = 0

    # Expansion only helps immediately if we have a crew for the extra slot. The
    # Expand style can build ahead when healthy and solvent. Forge waits for fusions.
    cost = 11 + 4 * (entrant.capacity - 2)
    has_surplus_crew = len(entrant.crew) > entrant.capacity
    building_ahead = entrant.style == "expand" and not under_pressure and number >= 4
    if (number >= style.expand_from and entrant.capacity < MAX_CAPACITY
            and (has_surplus_crew or building_ahead)
            and entrant.shards - cost >= reserve + (2 if building_ahead and not has_surplus_crew else 0)):
        entrant.shards -= cost
        entrant.capacity += 1
        spent["expand"] += cost

    while True:
        offers = _stall(rng, entrant.capacity)
        if audit:
            draw = {"offers": [{"name": ROSTER[i].name, "cost": ROSTER[i].price} for i in offers],
                    "recruited": []}
            draws.append(draw)
        while offers:
            board, before = _board(entrant.crew, entrant.capacity)
            candidates: list[tuple[int, int, int, int]] = []
            for position, index in enumerate(offers):
                unit = ROSTER[index]
                copies = entrant.crew.get(index, 0)
                if copies >= 2 or (not copies and len(entrant.crew) >= MAX_CREW):
                    continue
                updated = {**entrant.crew, index: copies + 1}
                _, after = _board(updated, entrant.capacity)
                gain = after - before
                if entrant.shards - unit.price < (0 if len(board) < entrant.capacity else reserve):
                    continue
                if gain > 0:
                    value = 4 * gain - unit.price + style.upgrade_bias * int(bool(copies))
                elif not copies and len(entrant.crew) <= entrant.capacity and not under_pressure:
                    value = 2  # a limited reserve crew for a future slot
                else:
                    continue
                if value > 0:
                    candidates.append((value, gain, -unit.price, -position))
            if not candidates:
                break
            value, gain, _, neg_position = max(candidates)
            position = -neg_position
            index = offers.pop(position)
            copies = entrant.crew.get(index, 0)
            entrant.crew[index] = copies + 1
            entrant.shards -= ROSTER[index].price
            spent["recruit"] += ROSTER[index].price
            recruits += 1
            fusions += int(copies == 1)
            if audit:
                draw["recruited"].append({"name": ROSTER[index].name, "cost": ROSTER[index].price,
                                          "fused": copies == 1, "power_gain": gain,
                                          "merit": value, "shards_after": entrant.shards})

        board, power = _board(entrant.crew, entrant.capacity)
        gap = max(0, entrant.capacity * (5 + number // 2) - power)
        chasing_fusion = entrant.style == "forge" and any(entrant.crew[i] == 1 for i in board)
        refresh_limit = style.refreshes + int(under_pressure)
        stop = ("refresh_limit" if refreshes >= refresh_limit else
                "reserve_floor" if entrant.shards - 2 < reserve + 2 else
                "crew_ready" if not (under_pressure or len(board) < entrant.capacity or gap >= 3 or chasing_fusion)
                else None)
        if audit:
            draw["after"] = {"capacity": entrant.capacity, "power": power, "shards": entrant.shards}
            draw["end"] = stop or "refresh"
        if stop:
            break
        entrant.shards -= 2
        spent["refresh"] += 2
        refreshes += 1

    stance = ("Recover" if under_pressure else
              "Build capacity" if spent["expand"] else
              "Find fusions" if chasing_fusion and refreshes else
              "Maintain strength" if recruits else "Bank reserve")
    result = {
        "name": entrant.name, "style": entrant.style, "stance": stance,
        "vitality_before": entrant.vitality, "loss_streak_before": entrant.losses,
        "capacity": entrant.capacity, "power": power,
        "crew": [{"name": ROSTER[i].name, "faction": ROSTER[i].faction, "fused": entrant.crew[i] == 2}
                 for i in board],
        "reserve_crew": len(entrant.crew) - len(board),
        "recruits": recruits, "fusions": fusions, "refreshes": refreshes,
        "economy": {"open": opening, "supply": supply, "reserve_bonus": reserve_bonus,
                    "recovery_bonus": recovery_bonus, **spent, "close": entrant.shards},
    }
    if audit:
        result["decision"] = {"crew_before": before_crew, "capacity_before": opening_capacity,
                              "reserve_target": reserve, "under_pressure": under_pressure, "draws": draws}
    return result


def _duel(left: Entrant, right: Entrant, strength: dict[str, int], number: int, rng: Random) -> dict:
    left_score = strength[left.name] + rng.randrange(7)
    right_score = strength[right.name] + rng.randrange(7)
    if left_score == right_score:
        winner = rng.choice((left, right))
    else:
        winner = left if left_score > right_score else right
    loser = right if winner is left else left
    damage = min(loser.vitality, 8 + number * 2 + min(8, abs(left_score - right_score) // 3))
    winner.losses = 0
    winner.wins += 1
    loser.losses += 1
    loser.defeats += 1
    loser.vitality -= damage
    return {
        "entrants": [left.name, right.name], "scores": [left_score, right_score],
        "winner": winner.name, "loser": loser.name, "damage": damage,
        "tie": left_score == right_score, "knockout": loser.vitality == 0,
    }


def simulate(*, seed: int, style: str, audit: bool = False) -> dict:
    """Run the entire match and return an audit trail with no times or external state."""
    if type(seed) is not int or not 0 <= seed <= MAX_SEED:
        raise ValueError(f"Seed must be an integer from 0 to {MAX_SEED}.")
    if style not in STYLES:
        raise ValueError("Choose forge, tempo, or expand.")
    rng = Random(seed)
    focus = Entrant("Pilot", style)
    entrants = [focus, *(Entrant(name, s) for name, s in RIVALS)]
    priority = rng.sample([e.name for e in entrants], len(entrants))
    order = {name: index for index, name in enumerate(priority)}
    elimination: dict[str, int] = {}
    strength: dict[str, int] = {}
    rounds: list[dict] = []
    for number in range(1, MAX_ROUNDS + 1):
        living = [e for e in entrants if e.vitality > 0]
        prepared = [_prepare(e, rng, number, audit=audit and e is focus) for e in living]
        strength.update({detail["name"]: detail["power"] for detail in prepared})
        rng.shuffle(living)
        combats = [_duel(living[i], living[i + 1], strength, number, rng)
                   for i in range(0, len(living) - 1, 2)]
        bye = living[-1].name if len(living) % 2 else None
        for e in living:
            if not e.vitality:
                elimination[e.name] = number
        vitality = {e.name: e.vitality for e in entrants}
        rounds.append({"round": number, "entrants": prepared, "combats": combats, "bye": bye,
                       "vitality": vitality, "remaining": sum(value > 0 for value in vitality.values())})
        if rounds[-1]["remaining"] == 1:
            break

    def placement(e: Entrant) -> tuple[int, int, int, int, int]:
        # Alive first; later knockouts before earlier ones. Break ties by wins,
        # last crew power and seeded priority independent of names.
        return (int(bool(e.vitality)), e.vitality or elimination[e.name],
                e.wins, strength[e.name], -order[e.name])

    standings = [
        {"place": place, "name": e.name, "style": e.style,
         "vitality": e.vitality, "power": strength[e.name], "wins": e.wins, "losses": e.defeats,
         "eliminated_in": elimination.get(e.name)}
        for place, e in enumerate(sorted(entrants, key=placement, reverse=True), 1)
    ]
    return {
        "rules": RULES, "synthetic": True, "seed": seed, "style": style, "focus": focus.name,
        "result": "last-standing" if rounds[-1]["remaining"] == 1 else "round-limit",
        "winner": standings[0]["name"], "rounds": rounds, "standings": standings,
    }
