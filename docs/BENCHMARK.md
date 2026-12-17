# Arena benchmark · frozen fictional Arena, RC3

The benchmark uses only the bundled Arena. All shops, entrants, policies and scores are fictional. The runner never reads the game, watches a screen, invokes a process, sends network requests, or adapts to a real match. It has no parameter-search mode. The separate TFT screenshot review and its [release gate](RELEASE.md) are unchanged.

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot benchmark --output arena-benchmark
```

Open `arena-benchmark/report.html`. The full suite is bounded at 600 matches of at most 12 rounds and took 7.4 seconds on the test Linux host. Use a **new directory** for a rerun. For a split-specific reproduction, add `--split tuning` or `--split heldout`. Adding `--json` prints the same structured summary as `summary.json`. A directory missing `SHA256SUMS.txt` is incomplete, not a partial benchmark to score.

## Experiment protocol

- **Fixed tournament and policies.** Run Forge, Tempo and Expand once per seed as Pilot against the same seven original Arena rivals. Original RC2 policy behavior is unchanged; only optional decision logging is added. A pair is the same **initial seed**, not identical simulated histories: differing policy choices can consume random values differently, and the field changes as entrants are eliminated.
- **Tuning split:** 410000–410119 inclusive (120 seeds, 360 matches). **Held-out comparison:** 910000–910079 inclusive (80 seeds, 240 matches). Styles were fixed before opening the holdout; reruns verify reproducibility, not another tuning opportunity. Retain the files as a baseline and register fresh disjoint evaluation seeds for future model changes.
- **Primary:** mean finishing place (1–8; lower is better). **Secondary:** share placing Top 4, share placing first, and share where Pilot reaches zero vitality by the **end of round 6, inclusive**, independent of placement. A living Pilot at the round limit is not an early knockout.
- **Uncertainty:** 2,000 seeded percentile bootstrap replicates over paired seed blocks within each split. All styles in a draw use the same sampled seed indices. A contrast is left minus right (fractional rate in JSON; percentage points in HTML). Intervals crossing or touching zero do not distinguish direction at this resolution. The intervals are marginal and exploratory, not multiplicity-adjusted and not estimates of real TFT outcomes.

## Outputs

| File | Use |
|---|---|
| `report.html` | Self-contained Vietnamese report with no scripts or embedded external links. |
| `summary.json` | Definitions, seeds, split-level metrics and paired intervals, Python/package version, engine/source and protocol SHA-256 digests. |
| `matches.csv` | One result per seed/style; binary columns are 0/1, empty elimination round means survived. |
| `decisions.jsonl` | One line per simulated round: beginning crew/capacity, reserve, each offered stall, recruits/fusions and refresh stop reason for Pilot, combat and vitality. Rows after Pilot is knocked out retain the match trajectory with `pilot: null`. |
| `SHA256SUMS.txt` | Integrity manifest written last. |

A specific match is reproducible with `rollpilot simulate --seed SEED --style STYLE`, using the same release. The audit data come only from that seeded simulation and do not import a replay, screenshot, patch data, account identifier or live event. To confirm the screenshot release is still blocked, run `uv run --locked python scripts/release_check.py --json`.

## One next experiment

Only use the tuning split to formulate a change. In rounds 2–6, Expand averaged **10.03 unused shards** after preparation versus Tempo's **5.77**. Expand entered combat with less crew power than its rival in **342/593** fights versus Tempo's **182/600**. This association is not a causal result, but it identifies an economy/early-strength tradeoff worth isolating.

Try one change **in the fictional simulator only**: for Expand in rounds 2–6 with crew power below its internal target, temporarily drop its healthy reserve by four synthetic shards. Keep every other Arena policy unchanged, and compare only against the frozen Expand baseline. Use the tuning split for implementation checks; then register a fresh held-out window, e.g. **920000–920119**, before running it. Predefine a meaningful mean-rank improvement (at least **0.25** places) and an early-KO guardrail (no more than **+5 percentage points**). Report paired differences and uncertainty before adopting it. **Not tested or implemented in this release.**
