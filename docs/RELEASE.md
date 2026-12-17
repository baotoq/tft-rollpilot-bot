# Release procedure · private first

**Scope.** A single saved English TFT Mobile shop, 1280 × 720. This increment adds a private post-match report, a local reference compiler and an evidence check. It neither runs on a live feed nor sends game input. The version is an engineering candidate, **not** a calibrated product or public release. The underlying [MVP](../specs/001-tft-rollpilot-mvp/spec.md) and [acceptance contract](../specs/001-tft-rollpilot-mvp/contracts/evidence.md) remain authoritative. No emulator validation is implied.

## Calibrate

1. Keep only original, uncropped, unmodified English PNGs from the same verified TFT Mobile release and set, obtained with appropriate permissions. Avoid private account labels, chat and notifications at capture time. Do not send account details or run RollPilot during play. Label the five original boxes, independent target choices and results **before** opening model output. Keep reference, tuning and held-out sessions disjoint. PC captures, promotional art and resized, cropped, re-encoded or unlabeled web images are not valid substitutes.
2. Run `uv run --locked rollpilot demo trial` to get a working example of the recipe format. Copy `trial/recipe.json` into a private folder beside the new references; **replace** the synthetic release/set/ID, geometry, names, thresholds and origin files. Coordinates are `[x,y,width,height]`, top left inclusive, bottom right exclusive. All five reference crops must have identical dimensions. Select two distinct textured anchors on the first frame outside the five card boxes, define the two search windows and at least two disjoint, textured card visibility regions. For each reference frame, enter five labels in screen order: canonical name, `"@empty"` for a verified empty or `null` to exclude uncertain regions. Include at least one verified empty and each supported name. Use stable frame geometry across the reference session. Only relative paths inside the recipe folder are allowed.
3. Compile from the manually labeled source frames. This is a mechanical crop-and-pin step, **not** automatic threshold selection. The second invocation below rebuilds only the synthetic sample for illustration.

```sh
uv run --locked rollpilot calibrate trial/recipe.json trial-rebuild --json
uv run --locked rollpilot inspect trial/shop.png --profile trial-rebuild/profile.json --json
```

4. For a real baseline, tune on **different** sessions. Verify empty slots, blur, occlusions, lookalikes, unseen champions, shifts and non-shop screens. Save every attempted threshold and selection rationale. Commit to the final profile before examining holdout results. Compile into a **new** folder. The compiler records the file and reference hashes in `profile.lock.json` and source digests in `sources.json`. The reader checks a present lock; release review requires it. A SHA-256 lock detects accidental drift, not the provenance or honesty of a self-supplied profile. Never use untrusted profiles. Keep raw captures and templates private and outside any public distribution.
5. Review each image after play using the exact declared release/set and optional canonical targets. A mismatch returns `baseline_mismatch` before image analysis. A missing, invalid or changed profile is a setup failure; unknown is not evidence of absence. No live recognition, overlay, account, network monitor or automated game input is provided.

## Verify a pinned roster separately

```sh
uv run --locked python scripts/prepare_set19_catalog.py --download --output trial/catalog.json
```

Pass `--source path/to/tft-champion.json` instead of `--download` to stay offline. Reject a digest mismatch; investigate updates intentionally. Data Dragon archive and in-file versions are recorded independently. Neither proves the patch of a mobile screenshot. The index keeps both Akali identities; map any two variants explicitly when assembling a name-level profile. The index is not a trained profile and does not download portrait files.

## Run the release gate

Prepare the private manifests from the [evidence schema](../specs/001-tft-rollpilot-mvp/contracts/evidence.md) under `private/fixtures/calibration/` and `private/fixtures/acceptance/`. Require at least 30 unique, independently labeled held-out shops from sessions not used in calibration. Include confirmed empty and unreadable states plus repeated target. Supply the three named `match.png`, `known.png`, `uncertain.png` scenarios, seven negative classes and direct decision cases. Only use `inspect` and `recommend` plus ordinary target flags in legacy error cases. Keep the compiled profile directory separate.

```sh
uv run --locked python scripts/release_check.py \
  --profile private/frozen/profile.json --fixtures private/fixtures \
  --verification private/verification.json --evidence private/check-01 --json
```

Use a **new** evidence directory each run. This command rejects missing profiles and thresholds; it checks input hashes and decoded-pixel duplicates across all splits, then runs fresh unit, CLI and acceptance checks. It rejects skips, absent cases, nonzero exits and stale attestations. The test harness validates calibration metadata, session separation, coverage, positions, accuracy, decisions, errors and timing. The minimums are 100% correctly ordered shops, ≥95% clear champion identification, 100% correct empty/uncertain states, 100% correct decisions and ≥95% complete fresh launches in three seconds. The process writes local overlays that include the original screen. **Do not upload private evidence or commit logs.**

After verifying the run, copy the four `binding` values printed by the command into a local copy of [verification.example.json](../reports/verification.example.json). Complete only truthful attestations. The release script checks local records, not identity, publisher approval or copyright ownership.

- Inspect all original overlays and adjudicate coordinate or state discrepancies. Record the date with a full ISO 8601 timestamp and zone after offline acceptance. A changed profile, code or manifest requires new evidence.
- Collect five distinct, pseudonymous uncoached first-use records. Record slots, verbatim explanation and human reason verdict per scenario. At least four people must correctly explain all three cases.
- Only after the offline gates pass, obtain three or more fresh, original Android captures at the matching release, language and display from an authorized test device. Never have RollPilot open during play; copying an already saved capture after the match is sufficient for this software check. Put originals under `private/fixtures/android/`; paths are relative to that directory. Record capture IDs, timestamps with zones, byte hashes, five independent slot labels in [CLI format](../specs/001-tft-rollpilot-mvp/contracts/cli.md), canonical targets, expected outcome and related slots. The release script runs fresh offline verification and checks manual attestations and distinctness; it never initiates ADB.
- Before player-facing distribution verify [Riot's TFT registration and policy requirements](https://developer.riotgames.com/docs/tft), product description, current notices, asset rights, supported OSes and maintainer signoff. Enter only a non-secret registration reference, not a key. Rerun the full gate with a fresh evidence directory. Exit 0 means **ready for manual release review**, never proof of public approval or deployment. Exit 1 means blocked.

The public CI job runs software tests and an installed-wheel smoke on Linux and macOS, not the private gate. It has read-only repository permissions and publishes no release or private data. Before a real release, validate all intended machines and dependencies, tag the reviewed immutable revision, archive a hash and signed provenance, and maintain a rollback copy of the previous matching wheel and profile. No push, tag, CI invocation, developer-portal submission or publication is part of this change.
