# Phase 0 research — TFT RollPilot MVP

These are design decisions. No screenshot corpus, recognition scores or device results are available yet.

## Runtime and interface

**Decision** — Package a local CLI with Python `>=3.12,<3.13`, a build backend and a `[project.scripts]` entry for `rollpilot`. Commit the lockfile during implementation and check it with `uv sync --locked`. See [uv project configuration](https://docs.astral.sh/uv/concepts/projects/config/) and [lock checks](https://docs.astral.sh/uv/concepts/projects/sync/).

**Rationale** — Separate inspect and recommend commands distinguish reading without targets from accidentally omitting required targets. English text supports first-time users. JSON exposes the same facts for tests.

**Alternatives considered** — A single optional target flag makes omission ambiguous. A web service adds a running process to a one-image workflow.

## Locating the shop

**Decision** — Decode the original raster once with OpenCV, ignoring orientation metadata. Reject unreadable files and incorrect dimensions before locating two stable, textured shop frame anchors outside the card contents. Search bounded windows with `matchTemplate` using `TM_CCOEFF_NORMED` and take the best finite peak via `minMaxLoc`. Reject flat templates and flat candidate patches. See [OpenCV matching tutorial](https://docs.opencv.org/4.x/d4/dc6/tutorial_py_template_matching.html) and [score definitions](https://docs.opencv.org/4.x/df/dfb/group__imgproc__object.html).

**Rationale** — Require both peaks above calibrated thresholds and consistent displacement within the calibrated tolerance. Translate all five reference rectangles by the first anchor's integer offset. Reject impossible geometry. This checks shop presence even when one portrait is obscured.

**Alternatives considered** — Blind fixed crops would also produce five slots on an unrelated screen. Multi-scale detection adds work outside the single resolution.

## Identifying a slot

**Decision** — Compare each visible card area against labeled portrait templates and a separate textured empty-slot reference. Keep the highest score per champion. Require a minimum score and a minimum lead over the next distinct champion. Require independent positive evidence for empty. Conflicting evidence, a failed visibility check, a tie or insufficient evidence yields unknown.

**Rationale** — Measure visibility using calibrated detail and template agreement across card subregions so a partial patch alone cannot establish a match. Unknown prevents unsupported rerolls. Validate this hypothesis on blur, overlays, unfamiliar portraits, empty slots and lookalikes before acceptance.

**Alternatives considered** — A forced nearest match always selects a champion. OCR depends on readable lettering. A learned classifier would need a separate training corpus.

## Establishing a reproducible baseline

**Decision** — Use English TFT Mobile at 1280 × 720. Record the actual release and set from the first calibration session. Collect examples for every supported champion and representative negatives. Use separate sessions for reference templates, tuning and held-out evaluation. Sweep candidate thresholds, geometry tolerances and margins on tuning cases. Discard settings that misclassify empty or unreadable cases or admit non-shop screens, then maximize correct clear names. If none qualify, revise the references and repeat calibration.

**Rationale** — Freeze the profile and catalog before evaluation. Exclude duplicate captures across splits. If evaluation informs changes, replace exposed evaluation images with fresh held-out cases. Use one baseline for all offline and Android checks.

**Alternatives considered** — Guessing thresholds or choosing the release from a patch announcement provides no evidence for the actual pixels. Reusing evaluation crops inflates measured accuracy.

## Validation boundaries

**Decision** — Exercise decision cases directly and test CLI streams and exit statuses with pytest and subprocesses. Time fresh installed CLI processes including startup and output collection. Only after offline acceptance, explicitly capture PNGs on the host with ADB. See [pytest capture](https://docs.pytest.org/en/stable/how-to/capture-stdout-stderr.html) and [Android screen capture](https://developer.android.com/tools/adb).

**Rationale** — This measures the user-visible operation and lets reviewers replay the same files without a device.

**Alternatives considered** — Timing only matching omits decoding and startup. A capture loop inside the CLI couples device access to ordinary analysis.
