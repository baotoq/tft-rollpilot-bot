# Quickstart — validating the MVP

The installed CLI and software tests are available. A frozen TFT profile and real labeled screenshots are still required for acceptance. See the [offline validation status](../../reports/offline-acceptance.md).

## Prepare the offline run

Use a host with uv and Python 3.12. From the repository root, install the locked project including pytest. Prepare the frozen English [profile](#prepare-a-recognition-profile) and [acceptance manifest](contracts/evidence.md). Use the filenames below for three labeled cases and record their actual targets in the manifest. Disconnect Android.

```sh
uv sync --locked --python 3.12
uv run --locked pytest tests/unit tests/contract
```

Require all direct decision cases to pass, including repeated matches, match plus unknown, all known without a match, five empty slots and no match with unknowns. Check trimmed and case-folded duplicates, invalid names, output streams and exit codes. Run without ADB installed or on PATH.

## Exercise both commands

Run the commands one line at a time. At each `read` command, type the requested value and press Enter. For `TARGET`, enter a canonical name in the frozen catalog. Choose cases where it occurs in slots 1 and 4 with slot 2 unreadable, is absent from five known slots, and is unseen with slot 2 unreadable, respectively.

```sh
fixtures=tests/fixtures/acceptance
read -r TARGET
.venv/bin/rollpilot inspect "$fixtures/match.png"
.venv/bin/rollpilot recommend "$fixtures/match.png" --target "$TARGET" --json
.venv/bin/rollpilot recommend "$fixtures/known.png" --target "$TARGET"
.venv/bin/rollpilot recommend "$fixtures/uncertain.png" --target "$TARGET"
```

Inspection shows five ordered boxes without a decision. Compare all five against the source. Expect Stop for 1 and 4, Reroll after checking all five, then Insufficient information pointing to 2. Check the [CLI contract](contracts/cli.md) for exact fields.

```sh
.venv/bin/rollpilot recommend "$fixtures/match.png"
.venv/bin/rollpilot recommend "$fixtures/match.png" --target "$TARGET" --target "__unsupported__"
.venv/bin/rollpilot inspect "$fixtures/wrong-size.png"
.venv/bin/rollpilot inspect "$fixtures/no-shop.png"
.venv/bin/rollpilot inspect "$fixtures/unreadable.bin"
```

Each command above should exit 2 with empty stdout. Expect two target errors, then resolution, shop location and decoding errors, respectively.

## Complete offline acceptance

```sh
uv run --locked pytest tests/acceptance -rs
```

Use the [review record](contracts/evidence.md) to verify SC-001–003, including manual checks of boxes and the fresh-process timing results. Complete these saved-image checks before Android validation. For SC-004 show five first-time users the three English text scenarios with their images and target lists in varied order. Ask each to identify relevant positions and explain the decision without coaching. Score each person across all three.

## Confirm on Android

Use an authorized Android device or emulator with ADB, matching release, set and English locale. Select the serial printed by the first command and enter it at the read step. Show a shop manually at 1280 × 720. Use a fresh directory for each validation run.

```sh
adb devices -l
read -r SERIAL
capture_dir=$(mktemp -d)
adb -s "$SERIAL" exec-out screencap -p > "$capture_dir/shop-01.png"
.venv/bin/rollpilot recommend "$capture_dir/shop-01.png" --target "$TARGET"
```

Repeat the final two commands for two other manually selected shops, changing both filenames to shop-02.png and shop-03.png. Keep the originals. Verify dimensions without resizing, label all five slots independently and check each recommendation against the chosen targets. Record SC-005 using the same evidence contract. Only capture uses [ADB](https://developer.android.com/tools/adb). All game actions remain manual.


## Prepare a recognition profile

Use original screenshots from the actual release and set. Follow the [calibration protocol](research.md#establishing-a-reproducible-baseline) with separate reference and tuning sessions. Use `ROLLPILOT_PROFILE` to point both the CLI and acceptance tests at an explicit local `profile.json` during calibration. The application otherwise reads `src/rollpilot/resources/profile.json` from the installed package.

```sh
export ROLLPILOT_PROFILE=/absolute/path/to/profile.json
```

The UTF-8 JSON profile uses the fields in this table. File paths are relative to the JSON document and use forward slashes. Use [box coordinates](data-model.md#screenshot-and-shop) throughout.

| Key | Value |
|---|---|
| `profile_id`, `release`, `set` | Nonempty strings identifying the profile and actual TFT baseline |
| `locale`, `width`, `height` | `"en"`, `1280`, `720` |
| `anchors` | Two objects with `reference` (image path) and `origin` (`[x, y]` on the reference screen). Use distinct textured patches outside the card boxes |
| `search_bounds` | Two original-screenshot boxes, in anchor order, that contain the respective reference anchor and cover its permitted movement |
| `reference_boxes` | Five left-to-right nonoverlapping boxes on the reference screen. The first anchor's observed offset translates all five together |
| `catalog` | Array of objects with a canonical `name` and array of `reference_crops` (image paths). Include a textured reference for each champion |
| `empty_references` | Array of paths to textured, independently labeled confirmed-empty crops |
| `visibility_regions` | At least two distinct `[x, y, width, height]` regions on the common card reference raster. Choose regions with detail across champion and empty references |
| `score_limits` | Minimum normalized cross-correlation scores `anchor`, `champion`, `empty`, and `visibility` in (0, 1]. Set `min_detail` to the minimum spatial standard deviation required in each visibility region, in 8-bit intensity units per color channel |
| `margin_limits` | `champion`, the minimum winning score lead over the strongest other champion, from 0 to 2. Ties stay unknown |
| `geometry_limits` | `max_anchor_delta`, the maximum difference in anchor offsets on either axis, in pixels |

Keep all champion and empty references the same size. The matcher aligns them with the upper-left of each reported slot box. References can cover a common subarea provided they fit in every slot box and their visibility regions are representative. Record the selected score, margin and geometry limits and their tuning results before opening the acceptance set. Place the validated profile and templates under `src/rollpilot/resources/` and rerun the installation to exercise bundled resources.
