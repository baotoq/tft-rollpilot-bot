---
description: "Dependency-ordered implementation and acceptance tasks for TFT RollPilot MVP"
---

# Tasks — TFT RollPilot MVP

**Input** [Specification](spec.md), [implementation plan](plan.md), [research](research.md), [data model](data-model.md), [CLI contract](contracts/cli.md), [evidence contract](contracts/evidence.md), and [quickstart](quickstart.md).

**Format** `- [ ] TNNN [P?] [Story?] Description with repository-relative paths`. `[P]` marks tasks that can run together once their stated prerequisites are complete. Story tags correspond to the specification. Field references with a data-model link point to the canonical rules for that group of fields, including fields described in prose.

## Phase 1 — Setup

- [ ] T001 Configure the `src/` package, Python 3.12, `opencv-python-headless`, NumPy, pytest and the `rollpilot` project script in `pyproject.toml`. Create `src/rollpilot/__init__.py` and an entry-point stub in `src/rollpilot/cli.py`. Configure packaging for the profile and reference assets added in T008, generate `uv.lock`, and verify `uv sync --locked --python 3.12`.

## Phase 2 — Foundation

- [ ] T002 Define dependency-free data records and shared validation in `src/rollpilot/domain.py`. Implement `Screenshot.image`, `Screenshot.width`, `Screenshot.height`, `Shop.slots`, `Slot.index`, `Slot.box`, `Slot.state`, and `Slot.name` as defined in [data-model.md — Screenshot and shop](data-model.md#screenshot-and-shop). Validate the complete slot sequence against the raster and catalog when constructing a located shop. Define immutable `RecognitionProfile.profile_id`, `RecognitionProfile.release`, `RecognitionProfile.set`, `RecognitionProfile.locale`, `RecognitionProfile.width`, `RecognitionProfile.height`, `RecognitionProfile.catalog`, `RecognitionProfile.anchors`, `RecognitionProfile.search_bounds`, `RecognitionProfile.reference_boxes`, `RecognitionProfile.visibility_regions`, `RecognitionProfile.score_limits`, `RecognitionProfile.margin_limits`, `RecognitionProfile.geometry_limits`, `RecognitionProfile.empty_references`, `CatalogEntry.name`, and `CatalogEntry.reference_crops` using [data-model.md — Recognition profile](data-model.md#recognition-profile). Leave decoding and pixel-level reference checks to vision.

## Phase 3 — User Story 1 · Inspect five shop slots from a saved screenshot (P1)

**Goal** Read the shop from one original English TFT Mobile screenshot at 1280 × 720. Show the five ordered results with original pixel boxes in English text or JSON.

**Independent test** With Android disconnected and ADB absent from `PATH`, run installed `rollpilot inspect` on labeled shops, including an unreadable slot, with no targets. Compare the order, positions, states and names with the source images. Verify unreadable files, wrong dimensions, and missing or unrelated shops produce their distinct errors.

### Tests

- [ ] T003 [P] [US1] Write subprocess contract tests in `tests/contract/test_inspect_cli.py` for text and JSON success, absence of target and recommendation fields, argument rejection, all three image errors, and setup failure for a missing or corrupt installed profile. Check exact exit status, stream, diagnostic fields and validation order against the [CLI contract](contracts/cli.md). Use calibration-side saved examples from T005 for the image cases and isolate profile corruption from the working profile.
- [ ] T004 [P] [US1] Write the saved-image recognition and geometry checks in `tests/acceptance/test_inspect.py` against the [evidence contract](contracts/evidence.md). Read the frozen manifest, verify the baseline and case digests, compare all five reported positions and labels with manual ground truth, and produce box overlays and per-slot verdicts for review. Report raw counts for ordered slots, clear supported names, confirmed empty slots and unreadable slots, and fail SC-001 if coverage or accuracy misses the required gate.

### Calibration and implementation

- [ ] T005 [P] [US1] Gather original, already-saved, uncropped English TFT Mobile screenshots at 1280 × 720 in `tests/fixtures/calibration/`. In `tests/fixtures/calibration/manifest.json`, record the actual game release and set, English locale, supported catalog, and distinct reference and tuning sessions. Label shop bounds, two stable frame anchors, examples for every supported champion, and negatives covering empty slots, blur, overlays, unfamiliar portraits, lookalikes and non-shop screens. Use these inputs to establish the baseline.
- [ ] T006 [US1] In `src/rollpilot/vision.py`, load the packaged profile and validate its references before use, including decoding, dimensions, variance and coverage for `RecognitionProfile.anchors`, `RecognitionProfile.empty_references`, `CatalogEntry.reference_crops`, and normalized uniqueness for `RecognitionProfile.catalog` as defined in [data-model.md — Recognition profile](data-model.md#recognition-profile). Decode `Screenshot.image` once with OpenCV, ignore orientation metadata, reject unreadable files and wrong dimensions in order, and verify the shop with two bounded, textured `TM_CCOEFF_NORMED` anchor peaks and calibrated displacement. Derive `Screenshot.width`, `Screenshot.height`, `Slot.index`, and `Slot.box` from the original raster per [data-model.md — Screenshot and shop](data-model.md#screenshot-and-shop). Reject impossible geometry or inconsistent anchors as `shop_not_found`.
- [ ] T007 [US1] Classify five located crops in `src/rollpilot/vision.py` after T006. Apply calibrated visibility checks across card subregions, best score per distinct champion, lead over the next champion, and independent evidence for empty. Return unknown for conflicts, ties, weak evidence and failed visibility checks. Build `Shop.slots` with `Slot.state` and `Slot.name` from [data-model.md — Screenshot and shop](data-model.md#screenshot-and-shop) using `RecognitionProfile.visibility_regions`, `RecognitionProfile.score_limits`, and `RecognitionProfile.margin_limits` from [data-model.md — Recognition profile](data-model.md#recognition-profile).
- [ ] T008 [US1] Using T005–T007, tune `RecognitionProfile.score_limits`, `RecognitionProfile.margin_limits`, and `RecognitionProfile.geometry_limits` against the separate tuning fold per [data-model.md — Recognition profile](data-model.md#recognition-profile) and the [calibration method](research.md#establishing-a-reproducible-baseline). Discard settings that admit non-shop screens or mislabel empty or unreadable slots, then maximize correct clear names. Freeze the validated profile in `src/rollpilot/resources/profile.json` and crops in `src/rollpilot/resources/templates/`. Record the selected baseline, split, threshold sweep, results and profile digest in `reports/calibration.md` before evaluating held-out cases.
- [ ] T009 [US1] Implement `rollpilot inspect` in `src/rollpilot/cli.py` using T006–T007. Validate syntax, resolve the installed profile, call vision once, and render five numbered boxes with English text or the exact JSON fields in the [CLI contract](contracts/cli.md). Match the specified exit codes and streams for argument, image and profile errors. Keep this route independent of targets and Android. Verify T003 against the frozen profile from T008.
- [ ] T010 [US1] Prepare `tests/fixtures/acceptance/manifest.json` and original inputs in `tests/fixtures/acceptance/` against the [evidence contract](contracts/evidence.md). Include at least 30 distinct valid, independently labeled PNGs from sessions held out from all calibration, with paths, digests, raw targets and manually derived recommendations. Include all errors and direct decision cases, and identify the named quickstart scenarios. Check for duplicate captures between splits and verify the frozen profile metadata after T008 before using these cases for acceptance.
- [ ] T011 [US1] With T003–T004 and T008–T010 complete, run the inspect contract and acceptance checks offline and record the five-slot, original-box, label and image-error results in `reports/inspect-offline.md`. Review the predicted overlays on the originals and resolve any coordinate discrepancies before passing SC-001.

## Phase 4 — User Story 2 · Decide whether to reroll (P1)

**Goal** Return Stop, Reroll, or Insufficient information with an English explanation and the relevant positions. One `recommend` run returns the five slots and the decision for the supplied targets.

**Independent test** Call the decision function directly with five slot records and canonical targets. Cover all three outcomes, including repeated matches alongside an unknown and five confirmed empty slots. No screenshot or device is needed. Verify the integrated CLI separately against saved images after the US1 inspection path is available.

### Tests

- [ ] T012 [P] [US2] Write direct tests in `tests/unit/test_decision.py` for every row of the [decision table](data-model.md#recommendation), including a single match, repeated matches with an unknown, all known with no match, five empty slots, and multiple unknowns without a match. Assert the outcome, ordered positions and reason facts with constructed slot records and no image or device access. Include direct target normalization cases covering case, edge whitespace, canonical spelling, deduplication, and rejected input.
- [ ] T013 [P] [US2] Write subprocess contract tests in `tests/contract/test_recommend_cli.py` for text and JSON output, canonical targets, slot parity with inspection, recommendation reasons and positions, and argument, target, image and profile errors. Verify error precedence, raw offending names, the empty invalid-name array for missing targets, exit status, streams and absence of a recommendation on error using the [CLI contract](contracts/cli.md).
- [ ] T014 [P] [US2] Write the end-to-end checks in `tests/acceptance/test_recommend.py` against the [evidence contract](contracts/evidence.md). Exercise direct decision fixtures and every input error for SC-002, verify the three saved-image quickstart outcomes, and compare each combined result with the manifest's manual labels and expected decision, recording discrepancies. For SC-003, use a fresh installed process per valid shop, time from just before launch through output collection and exit, and count complete successful results within three seconds against all attempts.

### Implementation

- [ ] T015 [US2] After writing T012, implement target validation and the pure `decide(slots, targets)` function in `src/rollpilot/decision.py`. Apply `TargetList.raw` and `TargetList.canonical` from [data-model.md — Target list](data-model.md#target-list). Produce `Recommendation.outcome`, `Recommendation.reason`, and `Recommendation.related_slots` from [data-model.md — Recommendation](data-model.md#recommendation), including all matching or unknown positions as applicable. Run T012 without importing vision or connecting Android.
- [ ] T016 [US2] After T009, T013 and T015, add `recommend` to `src/rollpilot/cli.py`. Validate command syntax, resolve the catalog, validate targets before reading the image, then call the US1 recognition path once and pass its records to `decide`. Render the same slot results as inspection with canonical targets and the recommendation in the contract format. Route failures to stderr with the required exit status and empty stdout. Keep capture and device input outside the package.
- [ ] T017 [US2] After T008–T010 and T012–T016, run the direct and recommendation contract tests and the saved-image CLI examples with Android disconnected and ADB absent from `PATH`. Record outcomes, positions, reason facts, errors, and parity with inspection in `reports/recommend-offline.md`.

## Phase 5 — Cross-cutting validation and release evidence

- [ ] T018 [P] Update `README.md` with locked installation, supported TFT baseline and image format, both installed CLI commands, and links to the [quickstart](quickstart.md) and evidence. Describe manual gameplay and the separate, capture-only Android validation path.
- [ ] T019 [P] After T011 and T017, run `uv run --locked pytest tests/unit tests/contract tests/acceptance` with the frozen profile and held-out images, without Android or ADB on `PATH`. Record SC-001–003 in `reports/offline-acceptance.md` with the raw denominators, fresh-process timing distribution, exact baseline and host, commands, differences and skipped checks per the [evidence contract](contracts/evidence.md). If acceptance evidence drives a recognition change, freeze the revised baseline, replace exposed held-out images with fresh cases, and repeat before live validation.
- [ ] T020 [P] After T017 verifies the quickstart examples, conduct the uncoached English first-use study with five first-time users. Present the three scenarios in varied order and record SC-004 in `reports/first-use.md`. Each of at least four participants must identify the relevant slots and explain all three decisions correctly. Record pseudonymous participant IDs and the answers for each scenario.
- [ ] T021 Only after T019 passes, use an authorized Android emulator or device matching the frozen release, set, English locale and 1280 × 720 landscape configuration. Follow the [quickstart capture procedure](quickstart.md#confirm-on-android) using `adb exec-out screencap -p` for at least three fresh, original captures. Select the shops manually, save the originals, label all five slots before comparison, and run the same installed CLI offline on each capture. Record the device configuration, dimensions, target lists, manual labels, output comparisons and the SC-005 verdict in `reports/android-validation.md`. Capture is the only ADB operation on the app. Repeat the saved-image gates after recognition or decision changes before collecting further live evidence.

## Dependencies and execution order

- **Foundation** `T001 → T002`. Both stories start after T002.
- **US1** Start T003, T004 and T005 together. Write the tests and observe the unimplemented behavior before adding recognition. Run T006 then T007. T008 requires the calibration images and vision code. T009 uses the vision code and verifies contract tests with T008's installed profile. Prepare the held-out labels independently and open acceptance evaluation only after the profile freeze. T011 verifies the complete inspection increment.
- **US2** Start T012, T013 and T014 together as soon as the foundation is ready. The contract and acceptance tests can be authored against the documented fixtures before those are available for execution. Run the direct tests before implementing T015. The direct decision lane can finish while vision is in progress. T016 follows T009 so edits to `src/rollpilot/cli.py` are serialized, and T017 verifies the integrated path against the frozen profile and fixtures.
- **Release evidence** T018 and T019 can run in parallel after both stories, alongside T020 once T017 has verified the quickstart examples. T021 requires the saved-image SC-001–003 to pass in T019. All five criteria must be verified for full MVP acceptance. Record blocked or skipped checks with reasons in the corresponding report.

## Parallel examples

- **US1** After T002, one implementer can write the CLI contract tests (T003), another can write the recognition acceptance checks (T004), and another can gather and label calibration cases (T005).
- **US2** After T002, write direct decision tests (T012), recommendation CLI contract tests (T013), and saved-image recommendation acceptance checks (T014) in separate files. T015 can run alongside the US1 vision implementation once its direct tests are written.

## Implementation strategy

1. Deliver US1 as the first independently verifiable increment. Demonstrate five ordered slot results and explicit uncertainty on saved images.
2. Add the independently tested US2 decision and connect it to the same saved-image workflow. Both P1 stories are required for the MVP.
3. Run the saved-image acceptance gates and the first-use study on the frozen baseline. Collect Android confirmation evidence after saved-image acceptance passes. The product accepts one screenshot at a time, and players perform all in-game actions.
