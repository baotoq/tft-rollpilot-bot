# Offline acceptance status

On 2026-12-13, 43 software checks passed and three TFT acceptance checks were skipped because the frozen TFT profile was missing. The run also lacked original reference, tuning, and held-out screenshots. ADB was absent from the host PATH, and installed CLI test subprocesses ran with PATH restricted to the system defaults.

| Item | Value |
|---|---|
| Source revision | Working tree based on `476890b` |
| Host | Apple M1 Pro, 16 GB, macOS 27.0.1 (26A434), arm64 |
| Tools | uv 0.13.15, CPython 3.12.16, OpenCV 4.14.0, NumPy 2.5.5, pytest 9.2.0 |
| Frozen TFT release, set, catalog, profile digest and manifest digest | Pending calibration and fixture preparation |
| Real TFT shops, labeled slots and fresh-process timing attempts | 0 shops, 0 slots, 0 timing attempts |

```sh
uv sync --locked --python 3.12
uv run --locked pytest tests/unit tests/contract tests/acceptance -rs
```

The 43 passing checks covered image-independent decisions and installed CLI behavior with locally generated images. A separate wheel smoke check verified that a profile and PNG references included under the package resource directory are discoverable at runtime. The wheel built from this checkout reported the expected profile setup error. A temporary set of 30 generated cases also exercised the acceptance harness, including evidence generation. The TFT acceptance counts below refer to real inputs.

| Gate | Status |
|---|---|
| SC-001 | Unverified. No real shops were available for slot labels, coordinates or overlays |
| SC-002 | Unverified. Direct decision and CLI software checks passed. The held-out TFT cases and quickstart screenshots were unavailable |
| SC-003 | Unverified. No valid TFT requests were available for acceptance timing |

See the [evidence contract](../specs/001-tft-rollpilot-mvp/contracts/evidence.md) for the required corpus and reports, [calibration status](calibration.md) for the missing baseline, [first-use status](first-use.md) for SC-004, and [Android status](android-validation.md) for SC-005.
