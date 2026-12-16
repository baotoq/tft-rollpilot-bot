# TFT RollPilot Bot

RollPilot reads five shop slots from a saved TFT Mobile screenshot. It can recommend Stop, Reroll, or Insufficient information for a list of target champions. The player performs all game actions manually.

## Install

Use Python 3.12 and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot --help
```

## Read a saved shop

The MVP is designed for original, uncropped 1280 × 720 landscape screenshots from one English-language TFT Mobile release and set. Use PNGs for calibration and acceptance. This checkout has no calibrated TFT release, set, or champion catalog yet. The commands require a frozen recognition profile and report `profile_error` until one is installed or supplied locally.

```sh
uv run --locked rollpilot inspect shop.png
uv run --locked rollpilot recommend shop.png --target 'Champion Name' --json
```

Replace `Champion Name` with a champion in the profile catalog. Repeat `--target` for additional champions. Inspection shows each slot's original pixel box and either a champion name, Confirmed empty, or Unknown. A recommendation points to every matched target slot or every slot that needs another look. Reroll requires five known slots and no target match.

The [public-image demo](reports/calibration.md#public-image-demo) provides a reproducible trial on two historical Set 3 shops with a five-champion profile.

## Verify

```sh
uv run --locked pytest tests/unit tests/contract tests/acceptance -rs
```

The unit and CLI contract tests exercise the decision logic and offline pipeline with generated images. The TFT acceptance tests require a frozen profile and independently labeled originals. After the saved-image acceptance checks pass, the separate Android procedure uses ADB only to capture screenshots for review.

See the [quickstart](specs/001-tft-rollpilot-mvp/quickstart.md), [evidence contract](specs/001-tft-rollpilot-mvp/contracts/evidence.md), and [offline validation status](reports/offline-acceptance.md).
