# RollPilot 0.2.0rc1 · local verification

**Verdict: HOLD.** No public release. Engineering checks on 2026-12-17 UTC, based on `codex/001-tft-rollpilot-mvp` at `618e652b8553734c7d427a8d662f820a3197d2d4`. The default branch at the time of the check was still the Spec Kit scaffold. This candidate extends the actual MVP branch; it does not replace a calibrated live product.

| Check | Observed |
| --- | --- |
| Existing branch | 43 tests passed; 3 acceptance tests skipped due to no frozen profile |
| Candidate software | 61/61 unit and CLI contract checks passed. No production TFT corpus was used |
| Packaging | Python 3.12.16, uv 0.13.15, OpenCV 4.14.0.94, NumPy 2.5.5, Pillow 13.0.0. Two local builds yielded identical wheel bytes. Clean-venv installation from hash-checked runtime dependencies, `uv pip check`, version, demo, inspect and review all passed outside the checkout |
| Visual review | Playwright/Chromium loaded the generated synthetic HTML locally at 430 and 1240 CSS pixels wide, with JavaScript disabled. Five crops rendered; matches 1 and 4, unknown 2, empty 3 and different marker 5. No HTTP request or horizontal overflow |
| Real-image acceptance, SC-001–003 | **Unverified.** 0 qualifying held-out TFT Mobile originals, 0 measured accuracy slots, 0 accepted timing attempts. No current frozen profile. The gate exits 1; the three real-data tests are skipped, not counted as passes |
| First use, SC-004 | **Unverified.** 0/5 participants. No human study runs |
| Android, SC-005 | **Unverified.** 0/3 new device shop captures. No device, emulator, live prompts, game input or account access |
| Distribution | **Not performed.** No hosted action was triggered, no macOS runner was tested here, no Riot registration was submitted or independently established, no external release |

## Web evidence, 2026-12-17

- [Official patch 19.2](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/) was dated December 15. It establishes a Set 19 release context, not the provenance of a gameplay image.
- The [English Data Dragon file](https://ddragon.leagueoflegends.com/cdn/16.24.1/data/en_US/tft-champion.json) had SHA-256 `66c547d619290d5306d767fdf8c266873d1359fea9ec6c01c337aa313f29bf4f`, archive and JSON version `16.24.1`, 94 distinct IDs and 93 display names. Akali appears as both `DA_Akali_TrueDamage19` and `DA_AkaliKDA19`. Both direct download and local import produced identical indexes. Sampled Ahri splash and icon headers were 256 × 152 and 128 × 128. The in-file version cannot be treated as the mobile game release. [Riot's export and policy reference](https://developer.riotgames.com/docs/tft).
- The previously pinned [BlueStacks guides](calibration.md#public-image-demo) were downloaded locally and matched all three SHA-256 values. The historical Set 3 demo identified empty / Malphite / Graves / Zoe / unknown on the beginner frame, and Graves / Fiora / Zoe / Leona / Zoe on the comps frame. The closed screen was rejected. These were 1562 × 886 JPEGs with emulator controls, normalized to the demo viewport. Both shops contributed their own references: **not held out**, not current, not a benchmark. No downloaded art or derived third-party crops are included in this candidate.
- A checked [Mobalytics guide](https://mobalytics.gg/tft/guides/tft-beginners-guide) illustration was a 1012 × 589 JPEG, not an original 1280 × 720 mobile PNG. Official promotional art, shop-cropped datasets and [previously checked public screenshots](public-screenshot-sources.md) did not provide evidence of independently annotated original frames from the chosen release and configuration. This is the result of a bounded search, not a claim no such corpus exists.

## Reproduction

Run the [quickstart](../QUICKSTART.vi.md), the private [release procedure](../docs/RELEASE.md) when the inputs exist, and the public demo steps in [calibration.md](calibration.md#public-image-demo). In a fresh installed shell run `uv run --locked pytest -q -rs` and `uv run --locked python scripts/release_check.py --json`. The latter must not go green on this software-only bundle.
