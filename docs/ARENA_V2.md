# Arena v2 · offline monitor and fixed evaluation

This is a **fictional, precomputed replay**, not a bot for TFT and not live game advice. The monitor advances a previously completed Arena simulation. It never reads real match data, screens, input devices, API traffic or external assets. There is no game-client input or output channel.

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot simulate --rules v2 --seed 42 --style tempo --player arena-monitor.html
uv run --locked rollpilot evaluate --output arena-v2-holdout
```

Open `arena-monitor.html` locally. Use Play/Pause, previous/next round, speed or the seek slider. The page shows the current round, Pilot HP, shards, crew power, offers, recruitment, combat result and eight standings. The monitor payload is embedded from the just-completed run, not imported from other files; the only script is static and hash-pinned in a Content Security Policy that also blocks connections. For a static version, use `--html` instead of `--player`.

## How v2 randomness is isolated

The event key uses the rules identifier, original integer seed, purpose, round number, stable identity and draw counter. Per-entrant stall streams do not share state. Pair ordering comes from per-entrant round keys, independent of any stall. Combat uses a canonical pair identity and a separate stream, so a pair's jitter doesn't shift if a young crew spends more draws. Actual purchases and crew powers can change outcomes; if the remaining field changes, legitimate opponents and byes may also change. Do not infer identical trajectories across strategies just from isolated randomness.

Version 1 remains the default for `simulate`. RC4 preserved its package files, v1 replay and frozen RC3 benchmark runner. [RC5](../reports/tempo-ab.md) introduces an optional reserve cap and a Pilot-only hook; source hashes change, default replay data do not. The frozen RC3 `benchmark` matches, statistics and decision traces are unchanged; metadata records the current package version, so its report footer, summary provenance and checksum manifest change. Arena v2 is opt-in with `--rules v2`.

## Frozen evaluation protocol

- **Protocol `arena-v2-tempo-holdout-1`.** Test the unchanged Tempo policy against the original seven synthetic rivals, one match per seed **930000 through 930099 inclusive**. A fixed seed list and frozen policy were specified before opening this window. No search over seeds, retries, alternatives or tuning within this evaluation.
- **Primary:** observed first places out of 100. **Secondary:** top-four count, mean finish, and count knocked out by the **end of round 6, inclusive**. Include Wilson 95% intervals for the three binary outcomes. These are descriptive for the synthetic model, not a calibrated statement about TFT. A window can have **zero wins**; there is no promise of 100 wins.
- `evaluate` writes `evaluation.json`, `matches.csv`, `decisions.jsonl` and a local `report.html`. Completion is marked by `SHA256SUMS.txt`. Files hold version and source hashes. Reruns verify the same outputs; do not use this held-out window again to validate a new strategy. Use a new output directory on every run.

No policy adaptation is enabled in RC4. A separately designed tuning experiment must compare a frozen baseline and one change on developmental seeds before opening a fresh disjoint holdout. The screenshot-review feature and [independent GA gate](RELEASE.md) are unchanged.
