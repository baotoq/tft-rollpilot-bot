# Recognition calibration

MVP calibration requires original, uncropped English TFT Mobile screenshots at 1280 × 720 from a verified release and set. The installed profile and independent capture corpus are pending.

The loader and matcher were exercised using temporary generated images. These inputs provide software coverage for anchor displacement, original box coordinates, recognition and failure handling. TFT calibration evidence requires separate reference and tuning sessions with labeled shop bounds, stable anchors, examples for every supported champion and the required negative cases.

On 2026-12-17, the Android 14 emulator started and ADB reported a native display size of 720 × 1280 in portrait. TFT Mobile was absent and Google Play required sign-in. Zero shop captures were collected. The software suite passed 43 tests, and three TFT acceptance tests were skipped because the frozen profile was unavailable.

See [profile preparation](../specs/001-tft-rollpilot-mvp/quickstart.md#prepare-a-recognition-profile) and the [calibration protocol](../specs/001-tft-rollpilot-mvp/research.md#establishing-a-reproducible-baseline).

## Public-image demo

The demo uses two public English TFT Mobile shop images and one shop-closed image from BlueStacks. The visible champions and traits identify Galaxies (Set 3). Patch 10.7 is an assumption from the comps article title. The 1562 × 886 JPEGs include emulator controls. Preparation crops those controls and resizes the game viewport to 1280 × 720. Reported boxes are in the resulting PNGs. [BlueStacks comps guide](https://www.bluestacks.com/blog/game-guides/teamfight-tactics/tft-best-teams-en.html) · [BlueStacks beginner guide](https://www.bluestacks.com/blog/game-guides/teamfight-tactics/tft-beginner-guide-en.html)

Run from the repository root after installing the locked project. The preparation script verifies the SHA-256 of each public source. The PNGs, crops, and opt-in profile are generated under the ignored `reports/generated/public-shop/` directory.

```sh
uv run --locked python scripts/prepare_public_shop_demo.py
(
  demo=reports/generated/public-shop
  export ROLLPILOT_PROFILE="$demo/profile.json"
  uv run --locked rollpilot inspect "$demo/beginner.png"
  uv run --locked rollpilot recommend "$demo/beginner.png" --target Graves
  uv run --locked rollpilot recommend "$demo/comps.png" --target Malphite
  uv run --locked rollpilot recommend "$demo/beginner.png" --target Leona
)
```

The comps image supplies the two anchors and four champion references. The beginner image supplies Malphite and the confirmed-empty reference. Graves and Zoe matched across the two images. The second Zoe in the comps image initially fell below the visibility threshold. Moving the second visibility region to a more stable part of the card restored the match at the same threshold. The shop-closed image was rejected, and Jarvan IV, which is outside the demo catalog, was reported as Unknown.

| PNG | Slots in order | Target | CLI result |
|---|---|---|---|
| `beginner.png` | Empty, Malphite, Graves, Zoe, Unknown | Graves | Stop at slot 3 |
| `beginner.png` | Empty, Malphite, Graves, Zoe, Unknown | Leona | Insufficient information at slot 5 |
| `comps.png` | Graves, Fiora, Zoe, Leona, Zoe | Malphite | Reroll after checking slots 1–5 |
| `comps.png` | Graves, Fiora, Zoe, Leona, Zoe | Zoe | Stop at slots 3 and 5 |
| `shop-closed.png` | — | — | `shop_not_found`, exit 2 |

Both shop images contributed references, so these results measure a demo on the sampled layout. Held-out recognition accuracy, verification on current TFT Mobile, and Android validation remain pending.
