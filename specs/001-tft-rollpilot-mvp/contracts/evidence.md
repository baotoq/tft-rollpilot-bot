# Acceptance evidence contract

## Inputs

Keep calibration files separate from `tests/fixtures/acceptance/`. Within acceptance, provide a UTF-8 `manifest.json` with the following fields.

| Field | Required contents |
|---|---|
| `baseline` | Frozen profile ID and digest, release, set, English locale, canonical supported names, resolution and labeling convention |
| `shops` | At least 30 distinct valid held-out full-screen captures from separate sessions from calibration. Each has a case ID, session ID, relative image path, file digest, five manually labeled [slots](../data-model.md), raw targets and expected recommendation |
| `errors` | Case ID, path, arguments and expected [error](cli.md) for each error class. Include unreadable bytes, incorrect size, unrelated screen, absent shop, missing targets, blank input and a mixed list with unsupported names |
| `decisions` | Direct five-slot inputs, canonical targets, expected outcome, related slots and reason facts. No image paths needed |

Use PNG captures for the baseline. Include clear supported portraits, confirmed empty, unreadable slots and repeated targets with at least one instance of each. Record labels independently of model output. Mark the shop card bounds using the same frame edges as calibration. Overlay predicted rectangles on the original for review against each labeled card. Require each rectangle to enclose the intended card content without including adjacent card content. Record a per-slot position verdict and investigate any coordinate discrepancy before passing.

### Manifest fields used by the offline checks

- `baseline.profile_digest` is the SHA-256 of the profile JSON, in lowercase hex. `baseline.reference_digests` maps each reference path in the profile to its file SHA-256. Include `profile_id`, `release`, `set`, `locale` (`"en"`), `resolution` (`[1280, 720]`), `catalog` (names in profile order), and a `labeling_convention` string.
- Each `shops` entry includes `id` (letters, digits, underscores or hyphens), `session_id`, fixture-relative `path`, `sha256`, five `slots` in CLI format, raw `targets`, and a `recommendation` with `outcome`, `related_slots`, and optional `reason_contains` substrings. Label the five card boxes independently using the agreed frame edges. Automated position verdicts check that each box includes the labeled card without overlapping any other labeled card. Review the reported coordinate differences and overlays before recording SC-001.
- Each `errors` entry includes `id`, `kind`, `path`, `args`, and `expected`. List the command as the first argument, followed by any flags and flag values. The check inserts the image path and adds `--json`. `expected` contains `code`, `message_contains` (diagnostic substrings), and `invalid_names` for target errors. Cover `unreadable`, `wrong-size`, `no-shop`, `unrelated`, `missing-targets`, `blank-target`, and `unsupported-target`.
- Each `decisions` entry includes `id`, five `slots` in CLI format, canonical `targets`, and an `expected` recommendation with `outcome`, `related_slots`, and any additional `reason_contains` substrings.
- The calibration manifest uses matching `release`, `set`, `locale`, `resolution`, and `catalog`. Also include `sessions` with distinct `id` and `role` (`reference` or `tuning`), and `images` with `session_id`, `path`, `sha256`, and the calibration labels. Keep session IDs distinct from acceptance sessions.

With real inputs present, the acceptance suite writes per-case output, raw counts, timings, and ground-truth overlays under `reports/generated/`. In the overlays, cyan marks the manual box and red marks the reported box. Use the source PNGs alongside the overlays for manual review.

## Review record

For each run store a report under `reports/` with date, revision, profile and manifest digests, host CPU, memory, OS, Python and library versions, commands, case IDs, expected and observed results, timings, failures and checks skipped with reasons. Keep original images traceable by path and digest. Record raw counts before computing ratios.

| Gate | Pass condition |
|---|---|
| SC-001 | For N ≥ 30 shops, N/N have five correctly positioned results in order. Correct clear supported names / all clear supported slots ≥ 95%, counting unknown predictions as misses. Empty and unreadable each require 100% correct state. Missing categories invalidate the run |
| SC-002 | All decision cases have correct outcomes, positions and reasons. Every input error yields the expected diagnostic and no recommendation. Compare every combined result against the supplied targets and manual labels, recording differences |
| SC-003 | Run one fresh installed recommend process per valid shop with its targets. Start a monotonic clock immediately before launch and stop after reading output and exit. Count only complete successful responses within 3 seconds. Divide by all attempts including failures. Require ≥ 95% |
| SC-004 | Record pseudonymous participant ID, scenario IDs, identified slots and explanation for five first-time users. At least four individuals must each get all three outcomes and their reasons right without coaching |
| SC-005 | Record device or emulator model, Android version, display configuration, screenshot dimensions, TFT baseline, capture identifiers, targets, manual labels and actual output. At least three valid captures must all show five correctly ordered slots and a manually verified recommendation |

A skipped gate remains unverified. Repeat offline checks after recognition or decision changes before collecting further live evidence.
