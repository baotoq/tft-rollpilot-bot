"""Offline command-line entry point for inspection and recommendations."""

from __future__ import annotations

import argparse
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict
import json
from importlib.metadata import version
import os
from pathlib import Path
import sys

from .decision import Recommendation, TargetList, decide, validate_targets
from .domain import RollPilotError, Shop


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise RollPilotError("invalid_arguments", message)


def _parser() -> _Parser:
    parser = _Parser(prog="rollpilot", allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"RollPilot {version('rollpilot')}")
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Read the five shop slots.", allow_abbrev=False)
    recommend = commands.add_parser(
        "recommend", help="Evaluate the historical decision rule on a saved post-match frame.", allow_abbrev=False
    )
    review = commands.add_parser("review", help="Save a private post-match HTML contact sheet.", allow_abbrev=False)
    review.add_argument("--output", type=Path, required=True, help="New local HTML file.")
    review.add_argument("--set", required=True, help="Declared set; must match the profile exactly.")
    review.add_argument("--release", required=True, help="Declared release; must match the profile exactly.")
    meta = commands.add_parser("meta-review", help="Compare a completed final-board record, offline.",
                               allow_abbrev=False)
    meta.add_argument("match", type=Path, help="Completed match JSON with exact set, patch and locale.")
    meta.add_argument("--html", type=Path, help="Save a new private HTML comparison.")
    form = commands.add_parser("meta-form", help="Create an offline form for completed final boards.",
                               allow_abbrev=False)
    form.add_argument("--html", type=Path, required=True, help="New self-contained HTML file.")
    demo = commands.add_parser("demo", help="Try a synthetic offline review.", allow_abbrev=False)
    demo.add_argument("directory", type=Path, help="New local directory for the sample.")
    prepare = commands.add_parser("calibrate", help="Compile manually labeled local references.", allow_abbrev=False)
    prepare.add_argument("recipe", type=Path)
    prepare.add_argument("directory", type=Path, help="New private profile directory.")
    for command in (inspect, recommend, review):
        command.add_argument("image", metavar="IMAGE", help="Original saved screenshot.")
        command.add_argument("--profile", type=Path, help="Local recognition profile JSON.")
    from .arena import STYLES
    live = commands.add_parser("arena-live", help="Run a local, incremental fictional Arena v2 match.",
                               allow_abbrev=False)
    live.add_argument("--json", action="store_true", help="Print launch URL as JSON.")
    arena = commands.add_parser("simulate", help="Complete a fictional offline arena match.", allow_abbrev=False)
    arena.add_argument("--seed", type=int, default=42, help="Reproducible seed from 0 to 4294967295.")
    arena.add_argument("--style", choices=tuple(STYLES), default="forge", help="Synthetic Pilot strategy.")
    arena.add_argument("--rules", choices=("v1", "v2"), default="v1", help="Arena rules version.")
    output = arena.add_mutually_exclusive_group()
    output.add_argument("--html", type=Path, help="Create a standalone local static replay.")
    output.add_argument("--player", type=Path, help="Create an interactive local replay from this simulated match.")
    experiment = commands.add_parser("tempo-ab", help="Reproduce the paired offline Tempo reserve experiment.",
                                     allow_abbrev=False)
    experiment.add_argument("--output", type=Path, required=True, help="New local directory; no data inputs.")
    evaluation = commands.add_parser("evaluate", help="Run the fixed 100-seed fictional Arena v2 holdout.",
                                     allow_abbrev=False)
    evaluation.add_argument("--output", type=Path, required=True, help="New local directory; no data inputs.")
    benchmark = commands.add_parser("benchmark", help="Compare fictional Arena styles on frozen paired seeds.",
                                    allow_abbrev=False)
    benchmark.add_argument("--split", choices=("all", "tuning", "heldout"), default="all")
    benchmark.add_argument("--output", type=Path, required=True, help="New local directory; no data inputs.")
    for command in (inspect, recommend, review, demo, prepare, arena, benchmark, evaluation, experiment, meta, form):
        command.add_argument("--json", action="store_true", help="Write structured JSON.")
    for command in (recommend, review):
        command.add_argument("--target", metavar="NAME", action="append", default=[],
                             help="Canonical target name. Repeat for multiple targets.")
    return parser


@contextmanager
def _quiet_native_stderr() -> Iterator[None]:
    # OpenCV and its decoders can bypass Python's stderr when an image is corrupt.
    with open(os.devnull, "wb") as sink:
        saved = os.dup(2)
        try:
            os.dup2(sink.fileno(), 2)
            yield
        finally:
            os.dup2(saved, 2)
            os.close(saved)


def _print_error(error: RollPilotError, json_output: bool) -> None:
    if json_output:
        detail = {"code": error.code, "message": str(error)}
        if error.invalid_names is not None:
            detail["invalid_names"] = error.invalid_names
        print(json.dumps({"error": detail}), file=sys.stderr)
    else:
        message = str(error).replace("\r", r"\r").replace("\n", r"\n")
        print(f"Error [{error.code}]. {message}", file=sys.stderr)


def _render(
    shop: Shop, json_output: bool, targets: TargetList | None, recommendation: Recommendation | None
) -> str:
    screenshot = shop.screenshot
    if json_output:
        payload = {
            **asdict(screenshot), "profile_id": shop.profile.profile_id,
            "slots": [asdict(slot) for slot in shop.slots],
        }
        if targets is not None and recommendation is not None:
            payload["targets"] = targets.canonical
            payload["recommendation"] = asdict(recommendation)
        return json.dumps(payload)

    lines = [f"{screenshot.image} ({screenshot.width} × {screenshot.height} px)"]
    for slot in shop.slots:
        label = slot.name if slot.state == "champion" else {
            "empty": "Confirmed empty", "unknown": "Unknown",
        }[slot.state]
        lines.append(f"{slot.index}. {list(slot.box)} {label}")
    if recommendation is not None:
        label = {"stop": "Stop", "reroll": "Reroll",
                 "insufficient_information": "Insufficient information"}[recommendation.outcome]
        lines.append(f"{label} — {recommendation.reason}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    options = args[:args.index("--")] if "--" in args else args
    json_output = "--json" in options
    try:
        parsed = _parser().parse_args(args)
        json_output = parsed.json
        if parsed.command == "arena-live":
            from .arena_live import serve
            try:
                return serve(json_output)
            except OSError as error:
                raise RollPilotError("arena_error", "Cannot open the local Arena server.", status=1) from error
        if parsed.command == "meta-form":
            from .meta_form import export
            info = export(parsed.html)
            print(json.dumps(info, sort_keys=True) if json_output else
                  f"Post-match form · {info['snapshot']}: {str(parsed.html)!r}")
            return 0
        if parsed.command == "meta-review":
            from . import meta_review
            report = meta_review.review(parsed.match, parsed.html)
            print(json.dumps(report, ensure_ascii=False, sort_keys=True) if json_output else
                  meta_review.describe(report))
            return 0
        if parsed.command == "tempo-ab":
            from .tempo_ab import export
            try:
                report = export(parsed.output, version("rollpilot"))
            except OSError as error:
                raise RollPilotError("export_error", "Use a new writable output directory whose parent exists.",
                                     status=1) from error
            except ValueError as error:
                raise RollPilotError("protocol_error", str(error), status=1) from error
            if json_output:
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            else:
                a, b = (report["holdout"][k]["wins"]["count"] for k in ("control", "candidate"))
                choice = "retain candidate for study" if report["paired"]["keep_candidate"] else "keep control"
                print(f"Fictional Tempo A/B: {a} vs {b} wins on {report['paired']['pairs']} pairs; {choice}.")
                print(f"Local report: {str(parsed.output / 'report.html')!r}")
            return 0
        if parsed.command == "evaluate":
            from .arena_evaluation import export
            try:
                report = export(parsed.output, version("rollpilot"))
            except OSError as error:
                raise RollPilotError("export_error", "Use a new writable output directory whose parent exists.",
                                     status=1) from error
            if json_output:
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            else:
                wins = report["metrics"]["wins"]["count"]
                print(f"Fictional Arena v2: {wins}/{report['matches']} wins with frozen Tempo")
                print(f"Local report: {str(parsed.output / 'report.html')!r}")
            return 0
        if parsed.command == "benchmark":
            from .benchmark import export_benchmark
            try:
                report = export_benchmark(parsed.output, selection=parsed.split, rollpilot_version=version("rollpilot"))
            except OSError as error:
                raise RollPilotError("export_error", "Use a new writable output directory whose parent exists.",
                                     status=1) from error
            if json_output:
                print(json.dumps(report, ensure_ascii=False, sort_keys=True))
            else:
                print(f"Fictional Arena: {report['matches']} matches · {report['trace_rows']} round records")
                print(f"Local report: {str(parsed.output / 'report.html')!r}")
            return 0
        if parsed.command == "simulate":
            if parsed.rules == "v2":
                from .arena_v2 import simulate
            else:
                from .arena import simulate
            try:
                replay = simulate(seed=parsed.seed, style=parsed.style, audit=parsed.player is not None)
            except ValueError as error:
                raise RollPilotError("invalid_arguments", str(error)) from error
            destination = parsed.html if parsed.player is None else parsed.player
            if destination is not None:
                from .files import write_new
                if parsed.player is None:
                    from .arena_report import render_arena as renderer
                else:
                    from .arena_player import render_player as renderer
                try:
                    write_new(destination, renderer(replay).encode("utf-8"))
                except OSError as error:
                    raise RollPilotError("export_error", "Use a new HTML file in an existing writable directory.") from error
            if json_output:
                print(json.dumps(replay, ensure_ascii=False))
            else:
                place = next(p["place"] for p in replay["standings"] if p["name"] == "Pilot")
                print(f"Fictional arena: {len(replay['rounds'])} rounds · Pilot #{place}/8 · winner {replay['winner']}")
                if destination is not None:
                    print(f"Local replay: {str(destination)!r}")
            return 0
        with _quiet_native_stderr():
            from .vision import inspect_image, load_profile

            if parsed.command == "calibrate":
                from .calibration import compile_profile
                info = compile_profile(parsed.recipe, parsed.directory)
                print(json.dumps(info) if json_output else
                      f"Candidate profile only: {info['champions']} names. Validate before use.")
                return 0
            if parsed.command in ("demo", "review"):
                from .review import review
                if parsed.command == "demo":
                    from .calibration import make_demo
                    make_demo(parsed.directory)
                    parsed.profile = parsed.directory / "profile.json"
                    parsed.image = str(parsed.directory / "shop.png")
                    parsed.output = parsed.directory / "review.html"
                    parsed.release = parsed.set = "Synthetic"
                    parsed.target = ["Prism"]
                override = parsed.profile or os.environ.get("ROLLPILOT_PROFILE")
                profile = load_profile(Path(override) if override else None)
                info = review(parsed.image, profile, parsed.target, parsed.release,
                              parsed.set, parsed.output)
                print(json.dumps(info) if json_output else f"Post-match review: {parsed.output}")
                return 0
            override = parsed.profile or os.environ.get("ROLLPILOT_PROFILE")
            profile = load_profile(Path(override) if override else None)
            targets = None
            if parsed.command == "recommend":
                names = (entry.name for entry in profile.metadata.catalog)
                targets = validate_targets(parsed.target, names)
            shop = inspect_image(parsed.image, profile)
        recommendation = decide(shop.slots, targets.canonical) if targets is not None else None
        print(_render(shop, json_output, targets, recommendation))
    except RollPilotError as error:
        _print_error(error, json_output)
        return error.status
    return 0
