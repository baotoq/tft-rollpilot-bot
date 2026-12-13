# Implementation Plan: TFT RollPilot MVP

**Branch** `codex/001-tft-rollpilot-mvp` · **Date** 2026-12-13 · **Spec** [MVP specification](spec.md)

**Input** `specs/001-tft-rollpilot-mvp/spec.md` · Spec Kit feature key `001-tft-rollpilot-mvp`

## Summary

Players run `rollpilot inspect` to read five slots or `rollpilot recommend` to see those slots and a decision together. OpenCV verifies the shop frame before matching each slot against calibrated references. A pure decision function stops on any target and permits a reroll only when all five slots are known and none match.

## Technical Context

| Area | Design |
|---|---|
| Language and tooling | Python 3.12, packaged with uv and pinned via `uv.lock` |
| Primary dependencies | `opencv-python-headless` and NumPy for image processing, standard-library `argparse` and `json` for CLI output |
| Storage | Local profile, templates, original screenshots, JSON labels and review reports. No persistent player state |
| Testing | pytest for rules, CLI contracts and offline acceptance. Separate first-use study and Android validation |
| Target platform | Local desktop CLI, macOS proposed as initial acceptance host. Android supplies validation images only |
| Performance goal | At least 95% of valid requests return five slots and a recommendation within 3 seconds including startup |
| Constraints | One uncropped landscape 1280 × 720 screenshot per invocation, one English TFT Mobile release and set, English CLI. No gameplay input or continuous monitoring |
| Scale | Five slots, at least 30 held-out shop images, five first-time users and at least three subsequent Android captures |

## Constitution Check

Review against the [constitution v1.0.0](../../.specify/memory/constitution.md). Both gates assess design compliance. Product acceptance remains unmeasured.

| Principle | Before Phase 0 | After Phase 1 |
|---|---|---|
| I. Shop scope | Pass · five slots and caller targets | Pass · [CLI](contracts/cli.md) exposes inspection and recommendation only |
| II. Saved screenshots first | Pass · independent offline path | Pass · [quickstart](quickstart.md) requires the saved-image checks before ADB |
| III. Explicit outcomes | Pass · preserve coordinates, uncertainty and input errors | Pass · [model](data-model.md) enforces ordered boxes and distinct states |
| IV. Testable rules | Pass · only slot results and validated targets required | Pass · decision table includes a match alongside uncertainty and all no-match cases |
| V. Separate device input | Pass · local analysis | Pass · ADB appears only in manual validation. No device event path |
| Technology and review | Pass · Python 3.12, uv, OpenCV and ADB | Pass · [evidence contract](contracts/evidence.md) records baseline, results and skipped checks |

## Project Structure

### Documentation (this feature)

```text
specs/001-tft-rollpilot-mvp/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── cli.md
│   └── evidence.md
└── quickstart.md
```

### Source Code (repository root)

Proposed implementation layout

```text
pyproject.toml
uv.lock
src/rollpilot/
├── cli.py
├── domain.py
├── decision.py
├── vision.py
└── resources/
    ├── profile.json
    └── templates/
tests/
├── unit/
├── contract/
├── acceptance/
└── fixtures/
    ├── calibration/
    └── acceptance/
reports/
```

**Structure Decision** — One Python package. The CLI validates targets against the local catalog, calls vision once and optionally passes the results to the decision function. Only vision needs image processing. The decision module imports domain types and has no image or device dependencies. ADB stays outside the package.

## Phase 0 — Research

[Research decisions](research.md) cover localization, classification, calibration, test isolation and latency. Measure the release, set, coordinates and thresholds on real calibration inputs before opening the acceptance set. The repository currently lacks those images.

## Phase 1 — Design & Contracts

| Scope | Design | Required evidence |
|---|---|---|
| US1 · FR-001–003 | Check file, dimensions and frame before classifying slots | SC-001 and image errors in SC-002 |
| US2 · FR-004–007 | Normalize targets, apply the decision table, explain relevant positions | SC-002–004 using direct cases and saved-image CLI runs |
| FR-008 | Freeze labels and profile, replay the same CLI against device captures | SC-001–003 before SC-005 |

No constitutional exceptions require approval. Planning ends at Phase 1.
