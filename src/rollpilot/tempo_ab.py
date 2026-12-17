"""Prespecified, offline paired test of one synthetic Tempo reserve change."""
from __future__ import annotations

import csv
from dataclasses import asdict
from functools import partial
from hashlib import sha256
from io import StringIO
from math import comb
from pathlib import Path
from platform import python_version

from . import arena, arena_v2
from .arena_evaluation import _binary
from .benchmark import EARLY_CUTOFF, Outcome, _append_trace, _json_bytes, _trace
from .files import write_new

PROTOCOL = "arena-v2-tempo-reserve-01"
DEVELOPMENT = range(440000, 440150)
HOLDOUT = range(940000, 940100)
CONTROL = 2
CANDIDATES = (1, 0)
FROZEN_FLOOR = 0  # Selected on 440000–440149, before opening 940000–940099.
LOW_HP = 45
ROUNDS = range(2, 7)


def _pilot(entrant: arena.Entrant, rng, number: int, *, audit: bool, floor: int) -> dict:
    cap = floor if number in ROUNDS and entrant.vitality <= LOW_HP else None
    return arena._prepare(entrant, rng, number, audit=audit, reserve_cap=cap)


def _match(seed: int, floor: int) -> dict:
    if floor == CONTROL:
        return arena_v2.simulate(seed=seed, style="tempo", audit=True)
    if floor not in CANDIDATES:
        raise ValueError("Unknown reserve floor.")
    return arena_v2._run(seed=seed, style="tempo", audit=True, prepare_pilot=partial(_pilot, floor=floor))


def _outcome(split: str, replay: dict) -> Outcome:
    pilot = next(p for p in replay["standings"] if p["name"] == replay["focus"])
    ko = pilot["eliminated_in"]
    return Outcome(split, replay["seed"], "tempo", pilot["place"], pilot["place"] <= 4,
                   pilot["place"] == 1, ko is not None and ko <= EARLY_CUTOFF, ko,
                   pilot["vitality"], len(replay["rounds"]), replay["result"])


def _metrics(rows: list[Outcome]) -> dict:
    n = len(rows)
    return {
        "matches": n, "wins": _binary(sum(row.win for row in rows), n),
        "top4": _binary(sum(row.top4 for row in rows), n),
        "early_ko": _binary(sum(row.early_elimination for row in rows), n),
        "avg_place": round(sum(row.place for row in rows) / n, 6),
    }


def _select(dev: dict[int, list[Outcome]]) -> int:
    """Only screen the two floor settings, never the control or holdout."""
    def score(floor: int) -> tuple[int, ...]:
        rows = dev[floor]
        return (sum(r.win for r in rows), -sum(r.early_elimination for r in rows),
                sum(r.top4 for r in rows), -sum(r.place for r in rows), floor)
    return max(CANDIDATES, key=score)


def _paired(control: list[Outcome], candidate: list[Outcome]) -> dict:
    if not control or any(a.seed != b.seed for a, b in zip(control, candidate, strict=True)):
        raise ValueError("Missing or mismatched pair.")
    if len({a.seed for a in control}) != len(control):
        raise ValueError("Duplicate seed.")
    gained = sum(not a.win and b.win for a, b in zip(control, candidate, strict=True))
    lost = sum(a.win and not b.win for a, b in zip(control, candidate, strict=True))
    discordant = gained + lost
    # Exact two-sided binomial sign test, conditioning on discordant pairs.
    lower = sum(comb(discordant, k) for k in range(min(gained, lost) + 1))
    p = min(1.0, 2 * lower / (2 ** discordant)) if discordant else None
    delta_ko = sum(r.early_elimination for r in candidate) - sum(r.early_elimination for r in control)
    return {
        "pairs": len(control), "wins_gained": gained, "wins_lost": lost,
        "wins_unchanged": len(control) - discordant, "net_wins": gained - lost,
        "exact_two_sided_p": p, "delta_early_ko": delta_ko,
        "keep_candidate": gained > lost and delta_ko <= 0,
    }


def _changed_floor(row: dict) -> bool:
    p = row["pilot"]
    return bool(p and row["round"] in ROUNDS and p["vitality_before"] <= LOW_HP
                and not p["decision"]["under_pressure"])


def _actions(row: dict) -> tuple | None:
    p = row["pilot"]
    if p is None:
        return None
    return (p["economy"]["expand"], p["refreshes"],
            [[r["name"] for r in d["recruited"]] for d in p["decision"]["draws"]])


def _pair_detail(seed: int, logs: list[list[dict]], places: list[int]) -> dict:
    # Compare actual recruitment, expansion or refresh decisions. A different
    # reserve or stop reason alone is not evidence of a changed move.
    first_cap = next((r["round"] for r in logs[1] if _changed_floor(r)), None)
    first_action = next((a["round"] for a, b in zip(*logs, strict=False)
                         if _actions(a) != _actions(b)), None)
    return {"seed": seed, "places": places, "first_cap": first_cap,
            "first_action": first_action, "logs": logs}


def _protocol() -> dict:
    return {
        "id": PROTOCOL, "synthetic": True, "rules": arena_v2.RULES, "entropy": arena_v2.ENTROPY,
        "development": [DEVELOPMENT.start, DEVELOPMENT.stop - 1],
        "holdout": [HOLDOUT.start, HOLDOUT.stop - 1],
        "control": CONTROL, "development_caps": list(CANDIDATES), "frozen_cap": FROZEN_FLOOR,
        "hp_max": LOW_HP, "rounds_inclusive": [ROUNDS.start, ROUNDS.stop - 1],
        "intervention": "Only Pilot's Tempo reserve may be lowered. Never raise an existing zero.",
        "selection": "Most wins, fewest early KOs, most top-four results, lowest mean place, highest cap.",
        "gate": "More paired wins and no more early KOs on all fresh holdout seeds.",
        "early_ko": f"Zero vitality by the end of round {EARLY_CUTOFF} inclusive.",
        "interpretation": "Descriptive Wilson 95% per arm. Exact paired sign test on discordant wins; "
                          "null p when no discordant pairs. A passed gate is not proof. "
                          "No adaptation to this window; next test needs disjoint seeds. Not TFT.",
    }


def run(version: str) -> tuple[dict, dict[str, bytes]]:
    """Reproduce the registered experiment, failing closed on selection drift."""
    from .tempo_report import render

    matches, trace = StringIO(newline=""), StringIO()
    columns = (*Outcome.__dataclass_fields__, "arm", "floor")
    writer = csv.DictWriter(matches, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    pairs = []
    trace_rows = 0

    def batch(split: str, seeds: range, floors: tuple[int, ...]) -> dict[int, list[Outcome]]:
        nonlocal trace_rows
        groups: dict[int, list[Outcome]] = {floor: [] for floor in floors}
        for seed in seeds:
            logs = []
            for floor in floors:
                replay = _match(seed, floor)
                result = _outcome(split, replay)
                groups[floor].append(result)
                arm = "control" if floor == CONTROL else f"cap-{floor}"
                row = asdict(result)
                writer.writerow({**{k: int(v) if type(v) is bool else v for k, v in row.items()},
                                 "arm": arm, "floor": floor})
                rounds = list(_trace(split, replay))
                logs.append(rounds)
                for r in rounds:
                    _append_trace(trace, {**r, "arm": arm, "floor": floor})
                trace_rows += len(rounds)
            if split == "holdout":
                pairs.append(_pair_detail(seed, logs, [groups[f][-1].place for f in floors]))
        return groups

    if not set(DEVELOPMENT).isdisjoint(HOLDOUT):
        raise ValueError("Development and holdout seeds overlap.")
    dev = batch("development", DEVELOPMENT, (CONTROL, *CANDIDATES))
    if _select(dev) != FROZEN_FLOOR:
        raise ValueError("Development diverged from the frozen selection. Holdout not opened.")
    test = batch("holdout", HOLDOUT, (CONTROL, FROZEN_FLOOR))
    protocol = _protocol()
    paired = _paired(test[CONTROL], test[FROZEN_FLOOR])
    paired["cap_changed_seeds"] = sum(p["first_cap"] is not None for p in pairs)
    paired["action_changed_seeds"] = sum(p["first_action"] is not None for p in pairs)
    summary = {
        "protocol": protocol, "matches": sum(len(r) for groups in (dev, test) for r in groups.values()),
        "trace_rows": trace_rows,
        "development": {str(f): _metrics(rows) for f, rows in dev.items()},
        "holdout": {"control": _metrics(test[CONTROL]), "candidate": _metrics(test[FROZEN_FLOOR])},
        "paired": paired,
        "provenance": {
            "rollpilot": version, "python": python_version(),
            "protocol_sha256": sha256(_json_bytes(protocol)).hexdigest(),
            "sources_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in
                               (Path(__file__).with_name(name + ".py") for name in
                                ("arena", "arena_v2", "benchmark", "arena_evaluation", "tempo_ab", "tempo_report"))},
        },
    }
    return summary, {
        "summary.json": _json_bytes(summary), "matches.csv": matches.getvalue().encode(),
        "decisions.jsonl": trace.getvalue().encode(), "report.html": render(summary, pairs).encode(),
    }


def export(destination: Path, version: str) -> dict:
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Experiment directory already exists.")
    if not destination.parent.is_dir():
        raise FileNotFoundError("Experiment output needs an existing parent.")
    summary, artifacts = run(version)
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, data in artifacts.items():
        write_new(destination / name, data)
    checksums = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(artifacts.items()))
    write_new(destination / "SHA256SUMS.txt", checksums.encode("ascii"))
    return summary
