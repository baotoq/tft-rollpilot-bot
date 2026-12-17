# RollPilot · offline review

**0.2.0rc8, not GA.** Review the five slots in a **saved, post-match** TFT Mobile screenshot. No game account, screen capture, emulator, network or device control is part of review. A frozen, current mobile recognition profile is **not** bundled. The built-in demo uses original geometric markers, not game assets. [Tiếng Việt: chạy thử](QUICKSTART.vi.md) · [Evidence and release gate](docs/RELEASE.md)

## Play the fictional Arena one round at a time

Run `python3 play.py` with Python 3.12 from the source root (Windows: `py -3.12 play.py`). No package installation needed. Open the printed **private loopback URL on the same computer**, then choose **Tự chơi** (auto) or **Tập từng vòng** (practice). Press Ctrl+C in the terminal to quit. Installed CLI: `rollpilot arena-live`.

The local page asks Arena v2 to compute the next round only when requested. It does not replay a finished match or connect to TFT. [Controls, timing and tests](docs/ARENA_LIVE.md)

## Fill in a completed board offline (no JSON editing)

Open the standalone `RollPilot-RC7.html` in a browser with JavaScript, or generate a fresh file:

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot meta-form --html RollPilot-RC7.html
```

Select **Điền ví dụ** and then **Đối chiếu sau trận** for the fictional example. For your own completed board, enter the actual patch, placement and distinct English unit names. The form is pinned to **Set 19 · 19.2 · en_US**. No external requests, game capture or automatic storage. Optional JSON export displays the record for manual copying. [Details and limits](docs/META_REVIEW.md#offline-form--rc7)

## Review a completed board against the December 17, 2026 snapshot

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot meta-review examples/final-board-19.2.json --html my-review.html --json
```

Open `my-review.html` locally. The included **example is fictional**. For a personal review, use your own manually entered final-board record, removing `"example": true`. The offline reference is limited to **Set 19, patch 19.2, en_US**: three community carry groups, guide labels and separate item examples, not a tier list. No automatic refresh, real-time guidance, win predictions or changes to Arena. [Inputs, provenance and limitations](docs/META_REVIEW.md)

## Compare Tempo on 100 new paired seeds

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot tempo-ab --output tempo-study
```

Open `tempo-study/report.html` for a local, round-by-round A/B comparison. On 100 new synthetic seed pairs the original won 18 times and the lower reserve won 17, with one early knockout each. **Keep the original.** No live match data or account required. [Protocol](docs/TEMPO_AB.md) · [Results and reproduction](reports/tempo-ab.md)

## Try without game data

From the source directory, with [uv](https://docs.astral.sh/uv/) installed:

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot demo trial
```

Open `trial/review.html` locally. Expect matches at 1 and 4, unknown at 2, confirmed empty at 3 and a different marker at 5. No third-party scripts or fonts are loaded. Use a new directory each run. The initial package installation needs the Python package index; the installed tool is offline.

## Run a fictional arena match

```sh
uv run --locked rollpilot simulate --seed 42 --style expand --html replay.html
```

Open `replay.html` on disk. Eight fictional entrants finish an entire simulated match. Pick `forge`, `tempo` or `expand`; the same seed and style reproduce the run. No TFT models, clients, real matches or device controls are involved. [Arena rules and sources](docs/ARENA.md)

## Play an Arena v2 replay

```sh
uv run --locked rollpilot simulate --rules v2 --seed 42 --style tempo --player arena-monitor.html
uv run --locked rollpilot evaluate --output arena-v2-holdout
```

Open `arena-monitor.html` for play/pause and live-style playback of a finished fictional simulation. Arena v2 isolates random streams. The evaluation measures frozen Tempo on 100 preset synthetic seeds and never uses TFT. [Monitor, randomness and evaluation](docs/ARENA_V2.md)

## Benchmark the fictional styles

```sh
uv run --locked rollpilot benchmark --output arena-benchmark
```

Open `arena-benchmark/report.html`. This compares 600 fictional matches across 200 paired seeds. CSV and per-round decision JSONL are saved locally. [Protocol, uncertainty and next experiment](docs/BENCHMARK.md)

## Review one saved frame

```sh
uv run --locked rollpilot review trial/shop.png --profile trial/profile.json \
  --set Synthetic --release Synthetic --target Prism --output another.html --json
```

The report embeds only the five observed card crops, names, coordinates, profile details and a partial input digest, never the entire screen or local path. Treat it as private: **inspect the actual crops before sharing**. Target names are optional and repeatable. The supplied release and set must agree with the chosen profile; they are declarations, not independently inferred from pixels. The CLI never guesses that an unreadable slot is empty.

The original offline commands are preserved for saved-image inspection and historical decision-rule tests. Do not use them during a match. The decision rule is not a live coaching feature.

```sh
uv run --locked rollpilot inspect trial/shop.png --profile trial/profile.json --json
uv run --locked rollpilot recommend trial/shop.png --profile trial/profile.json --target Prism --json
```

For older workflows, `ROLLPILOT_PROFILE` is supported. Explicit `--profile` wins. Without either, a missing packaged profile returns `profile_error`, not made-up labels. Only use a profile from a trusted source. All screenshot inputs are bounded local PNG/JPEG stills (≤8 MiB); real evidence requires original **English, uncropped 1280 × 720 landscape PNGs**. [Prepare a profile](docs/RELEASE.md#calibrate) · [Public historical demo](reports/calibration.md#public-image-demo)

## Verify locally

```sh
uv run --locked pytest -q tests/unit tests/contract
uv run --locked python scripts/release_check.py --json
```

The second command should return **exit 1, blocked** here. Software tests cannot replace real gameplay evidence. The manual release gate runs acceptance against separate private inputs and never publishes. See the [RC verification record](reports/rc-verification.md).

RollPilot is an independent project, not endorsed by Riot Games. Teamfight Tactics and related marks belong to Riot Games. Review [Riot's TFT policies](https://developer.riotgames.com/docs/tft) and registration obligations before making a product available to players.
