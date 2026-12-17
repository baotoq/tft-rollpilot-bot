# Tempo reserve A/B · RC5

**Keep the original Tempo.** This is an offline, fictional Arena v2 result, not a prediction about TFT. No gameplay or user data were used. [Protocol registered before evaluation](../docs/TEMPO_AB.md) (SHA-256 `47737b068d1e8df7399c727e54111565b9c5e017b974e85757751fa47ad8753f`).

## Reproduce

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot tempo-ab --output tempo-study
```

Use a **new** output directory. Open `tempo-study/report.html` locally. The page shows every held-out pair; it initially selects the first seed whose actions changed. Filter by changed floor, action or first-place status. Select a seed and step through rounds to compare HP, reserve, shards, power, offers, purchases, fusions, expansion and combat. The embedded viewer has a hash-pinned script and no network access. Without JavaScript the summary stays readable; full logs remain in `decisions.jsonl`.

The experiment writes `summary.json`, `matches.csv`, `decisions.jsonl`, `report.html` and finally `SHA256SUMS.txt`. A missing manifest means the export is incomplete. `--json` prints the summary. Pair on **split + seed**, then compare arms. In the logs, `floor` labels the experimental arm; `pilot.decision.reserve_target` is the floor actually applied that round. A null Pilot means it was already eliminated. No user-supplied input data, strategy overrides or custom seeds are accepted.

## Frozen selection

The original floor is 2. Test only a cap on Pilot's reserve, starting a round at HP ≤45/75, rounds 2–6. The normal pressure rule can already set the reserve to 0; the cap never raises it. Do not change the rivals. On 150 development seeds (440000–440149), the control recorded 44 wins. Both experimental caps recorded 43 wins, 104 top-four finishes and 7 early knockouts. Cap 0 won the prespecified mean-rank tiebreak, 3.4533 versus 3.4600 for cap 1. The selected cap was locked **before** opening the holdout; a drift in the development winner aborts the command before that step. The screen does not establish improvement.

## Held-out paired results

One match per arm on every seed 940000–940099, same seven rivals. The 100 seeds are new: do **not** compare these totals against RC4's different 100-seed window to estimate lift.

| Measure | Original | Cap 0 |
| --- | ---: | ---: |
| Wins | 18/100 | 17/100 |
| Wilson 95% interval for wins | 11.7–26.7% | 10.9–25.5% |
| Top four | 81/100 | 80/100 |
| KO by end of round 6 | 1/100 | 1/100 |
| Mean finish | 3.08 | 3.12 |

Of 100 pairs, 34 had a lower floor but just 9 changed recruitment, expansion or refresh actions. The change added **zero** wins and lost **one**, with 99 pairs unchanged on first place. One discordant pair gives an exact two-sided sign-test p-value of 1.0. This is **not** evidence of a reliable disadvantage; it simply fails the predefined requirement of more wins without more early knockouts. The original strategy remains the default.

For the one changed win (seed 940078), both started round 6 at 42 HP. The candidate spent 15 shards to expand, won the round and had one shard left. The control lost the round but carried 16 shards. It expanded on round 7, entered that fight with 47 power versus the candidate’s 37 in its parallel match, and ultimately finished first versus fifth. This is one trajectory, not a policy for future matches.

Total: 450 development matches + 200 held-out matches, 7,483 round records. Replays of the protocol only check reproduction; do not tune on the held-out seeds. Future experiments need a separate protocol and disjoint holdout.

## Compatibility

The optional reserve cap and Pilot-only preparation hook change the **source** hashes of `arena.py` and `arena_v2.py`, not the default strategy or rule selection. The original `simulate`, `benchmark` and `evaluate` commands do not select the candidate. Tests pin all-style RC4 replay outputs and byte-identical CSV/decision logs for both earlier benchmarks. Source hashes and package versions in provenance are intentionally updated. Screenshot recognition and its [independent GA gate](../docs/RELEASE.md) are unchanged.
