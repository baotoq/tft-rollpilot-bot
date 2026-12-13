# Quickstart — validating the planned MVP

These commands apply after implementation. The current scaffold does not include the package, locked dependencies, profile, screenshots or tests. No acceptance run has taken place.

## Prepare the offline run

Use a host with uv and Python 3.12. From the repository root, install the locked project including pytest. Prepare the frozen English [profile](data-model.md) and [acceptance manifest](contracts/evidence.md). Use the filenames below for three labeled cases and record their actual targets in the manifest. Disconnect Android.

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
uv run --locked pytest tests/acceptance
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
