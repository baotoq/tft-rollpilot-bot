"""Frozen synthetic Arena experiment. No data, state, or policy input from a client."""
from __future__ import annotations

from collections.abc import Iterable
import csv
from dataclasses import asdict, dataclass
from hashlib import sha256
from io import StringIO
import json
from math import ceil, floor
from pathlib import Path
from platform import python_version
from random import Random

from . import arena
from .files import write_new

BENCHMARK_ID = "arena-baseline-v1"
SEEDS = {"tuning": range(410000, 410120), "heldout": range(910000, 910080)}
STYLES = tuple(arena.STYLES)
PAIRS = (("tempo", "forge"), ("expand", "forge"), ("expand", "tempo"))
EARLY_CUTOFF = 6
BOOTSTRAP_SAMPLES = 2000
BOOTSTRAP_SEED = 190217
METRICS = ("avg_place", "top4", "win", "early_elimination")


@dataclass(frozen=True)
class Outcome:
    split: str
    seed: int
    style: str
    place: int
    top4: bool
    win: bool
    early_elimination: bool
    eliminated_in: int | None
    final_vitality: int
    match_rounds: int
    match_end: str


def _pair_metric(outcome: Outcome, measure: str) -> int:
    return outcome.place if measure == "avg_place" else int(getattr(outcome, measure))


def _metrics(rows: list[Outcome]) -> dict:
    n = len(rows)
    return {
        "avg_place": round(sum(x.place for x in rows) / n, 6),
        **{
            name: {"count": (count := sum(_pair_metric(row, name) for row in rows)),
                   "rate": round(count / n, 6)}
            for name in METRICS[1:]
        },
    }


def _difference(values: tuple[int, ...], indices: list[tuple[int, ...]]) -> dict:
    """95% marginal percentile interval over shared seed-block resamples."""
    n = len(values)
    samples = sorted(sum(values[i] for i in draw) / n for draw in indices)
    # Explicit lower/upper order statistics; no endpoint interpolation.
    lower = samples[floor((len(samples) - 1) * 0.025)]
    upper = samples[ceil((len(samples) - 1) * 0.975)]
    return {"delta": round(sum(values) / n, 6), "ci95": [round(lower, 6), round(upper, 6)]}


def _summarize(split: str, outcomes: list[Outcome]) -> dict:
    seeds = list(SEEDS[split])
    by_style = {style: {} for style in STYLES}
    for row in outcomes:
        if row.seed in by_style[row.style]:
            raise ValueError("Duplicate result for seed/style.")
        by_style[row.style][row.seed] = row
    if any(sorted(rows) != seeds for rows in by_style.values()):
        raise ValueError("Paired seeds are incomplete.")
    n = len(seeds)
    rng = Random(BOOTSTRAP_SEED + (split == "heldout"))
    indices = [tuple(rng.randrange(n) for _ in seeds) for _ in range(BOOTSTRAP_SAMPLES)]
    metrics = {style: _metrics(list(by_style[style].values())) for style in STYLES}
    contrasts = [
        {"left": left, "right": right, "metrics": {
            measure: _difference(tuple(_pair_metric(by_style[left][seed], measure) -
                                       _pair_metric(by_style[right][seed], measure)
                                       for seed in seeds), indices)
            for measure in METRICS
        }}
        for left, right in PAIRS
    ]
    # Detect exact ties from integer placement totals before presentation rounding.
    places = {style: sum(row.place for row in rows.values()) for style, rows in by_style.items()}
    leaders = [style for style in STYLES if places[style] == min(places.values())]
    return {"seeds": seeds, "n_pairs": n, "n_matches": len(outcomes),
            "results": metrics, "lowest_mean_place": leaders, "contrasts": contrasts}


def _trace(split: str, simulated: dict) -> Iterable[dict]:
    focus = simulated["focus"]
    for view in simulated["rounds"]:
        pilot = next((entrant for entrant in view["entrants"] if entrant["name"] == focus), None)
        combat = next((duel for duel in view["combats"] if focus in duel["entrants"]), None)
        opponent = next((name for name in combat["entrants"] if name != focus), None) if combat else None
        rival = next((entrant for entrant in view["entrants"] if entrant["name"] == opponent), None)
        yield {
            "split": split, "seed": simulated["seed"], "style": simulated["style"],
            "round": view["round"], "pilot": pilot, "pilot_vitality_after": view["vitality"][focus],
            "combat": combat, "bye": view["bye"] == focus, "remaining": view["remaining"],
            "rival_power": rival["power"] if rival else None, "vitality": view["vitality"],
        }


def _protocol() -> dict:
    return {
        "version": 1, "id": BENCHMARK_ID, "synthetic": True, "rules": arena.RULES,
        "fixtures": {name: {"first": seeds.start, "last": seeds.stop - 1, "pairs": len(seeds)}
                     for name, seeds in SEEDS.items()},
        "matchup": "One Pilot style versus the same seven rivals and initial seed. RNG consumption can diverge.",
        "styles": {name: asdict(style) for name, style in arena.STYLES.items()},
        "metric_definitions": {
            "avg_place": "Mean Pilot rank among eight; lower is better.",
            "top4": "Fraction of matches where Pilot rank is 1 through 4.",
            "win": "Fraction of matches where Pilot rank is 1.",
            "early_elimination": f"Pilot reached zero vitality by the end of round {EARLY_CUTOFF}, inclusive.",
        },
        "cutoff": EARLY_CUTOFF, "primary": "avg_place",
        "contrast": "Left minus right. Negative favors left for avg_place and early_elimination; "
                    "positive favors left for win and top4. JSON rates are fractions.",
        "interval": {"method": "paired seed-block nonparametric percentile bootstrap",
                     "samples": BOOTSTRAP_SAMPLES, "confidence": 0.95,
                     "bootstrap_seeds": {"tuning": BOOTSTRAP_SEED, "heldout": BOOTSTRAP_SEED + 1},
                     "warning": "Marginal, exploratory intervals; not adjusted for multiple comparisons. "
                                "Variation across fictional seeds, not TFT performance."},
        "holdout": "Read once after freezing the policies. Do not optimize on the held-out split or "
                   "reuse it to validate subsequent changes; register a new disjoint set of seeds.",
    }


def _json_bytes(payload: dict) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def _append_trace(stream: StringIO, record: dict) -> None:
    stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def run_benchmark(*, selection: str, rollpilot_version: str) -> tuple[dict, dict[str, bytes]]:
    """Analyze the frozen settings; no parameter search, external files or mutable state."""
    groups = tuple(SEEDS) if selection == "all" else (selection,)
    if any(name not in SEEDS for name in groups):
        raise ValueError("Unknown benchmark split.")
    outcomes: list[Outcome] = []
    trace = StringIO()
    trace_rows = 0
    for name in groups:
        for seed in SEEDS[name]:
            for style in STYLES:
                result = arena.simulate(seed=seed, style=style, audit=True)
                pilot = next(p for p in result["standings"] if p["name"] == result["focus"])
                eliminated = pilot["eliminated_in"]
                outcomes.append(Outcome(name, seed, style, pilot["place"], pilot["place"] <= 4,
                                        pilot["place"] == 1, eliminated is not None and eliminated <= EARLY_CUTOFF,
                                        eliminated, pilot["vitality"], len(result["rounds"]), result["result"]))
                for row in _trace(name, result):
                    _append_trace(trace, row)
                    trace_rows += 1

    csv_stream = StringIO(newline="")
    writer = csv.DictWriter(csv_stream, fieldnames=tuple(Outcome.__dataclass_fields__), lineterminator="\n")
    writer.writeheader()
    for outcome in outcomes:
        row = asdict(outcome)
        writer.writerow({name: int(value) if type(value) is bool else value for name, value in row.items()})

    protocol = _protocol()
    source = {
        "arena_py": sha256(Path(arena.__file__).read_bytes()).hexdigest(),
        "benchmark_py": sha256(Path(__file__).read_bytes()).hexdigest(),
        "protocol": sha256(_json_bytes(protocol)).hexdigest(),
        "rollpilot": rollpilot_version, "python": python_version(),
    }
    summary = {
        "protocol": protocol, "provenance": source, "selection": selection, "synthetic": True,
        "matches": len(outcomes), "trace_rows": trace_rows,
        "splits": {name: _summarize(name, [row for row in outcomes if row.split == name]) for name in groups},
    }
    return summary, {
        "summary.json": _json_bytes(summary), "matches.csv": csv_stream.getvalue().encode("utf-8"),
        "decisions.jsonl": trace.getvalue().encode("utf-8"),
    }


def export_benchmark(destination: Path, *, selection: str, rollpilot_version: str) -> dict:
    """Create a private new directory with a checksum manifest written only on completion."""
    from .benchmark_report import render_benchmark
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Benchmark directory already exists.")
    if not destination.parent.is_dir():
        raise FileNotFoundError("Benchmark output needs an existing parent.")
    summary, artifacts = run_benchmark(selection=selection, rollpilot_version=rollpilot_version)
    artifacts["report.html"] = render_benchmark(summary).encode("utf-8")
    destination.mkdir(mode=0o700, exist_ok=False)
    for name, data in artifacts.items():
        write_new(destination / name, data)
    checksums = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(artifacts.items()))
    write_new(destination / "SHA256SUMS.txt", checksums.encode("ascii"))
    return summary
