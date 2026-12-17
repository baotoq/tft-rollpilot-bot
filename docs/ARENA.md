# RollPilot Arena · fictional offline experiment

Arena is a **standalone simulator**, not a TFT player, clone, coach, or benchmark. It cannot connect to a game, account, API, screenshot, device or emulator. Do not use the separate screenshot-review feature during a match. This RC does not clear the TFT recognition [release gate](RELEASE.md).

```sh
uv sync --locked --python 3.12
uv run --locked rollpilot simulate --seed 42 --style expand --html replay.html
uv run --locked rollpilot simulate --seed 42 --style expand --json > replay.json
```

Open `replay.html` directly on disk. Everything runs before the replay is written. No assets or fonts are fetched; the page has no JavaScript. Expand a round to see simulated pairings, crew and expenditure. The default terminal output prints Pilot's place and the winner; the JSON contains the eight entrants' round-by-round state, expenditures, combat outcomes, eliminations and final standings. Use a **new** HTML filename on repeated runs. Changing the seed produces a different match; using the same seed, style and `fictional-arena-v1` release reproduces the replay.

| Style | Fictional behavior | What changes with the state |
|---|---|---|
| `forge` | Invest in matching parts and pair fusions. | Refreshes more when active units can fuse; delays expanding until there are spare crew. |
| `tempo` | Converts shards to immediate crew strength earlier. | Low reserves favor recruiting when an available unit improves the board or fills it. |
| `expand` | Saves and opens more crew slots. | Healthy crews can expand ahead of recruiting; wounded crews release part of the reserve. |

All three styles respond to losses and low vitality inside this standalone arena. They share a fictional budget and rules (no copied TFT shop odds, lineups, traits, levels or champion assets). The arena starts with eight entrants. Each round, they receive shards, prepare a crew, fight in seeded pairings and may get knocked out. An odd survivor group grants one bye. A run ends with one survivor or at 12 rounds, with remaining survivors ranked by vitality, combat wins, current crew strength and a seeded tie-break. The chosen style controls **Pilot only**; seven fictional rivals have fixed styles. No matches, live screens or personal data are imported.

## What informed the style names

- [Riot Set 19 patch 19.2 notes](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/) (December 15, 2026) discuss multiple archetypes and distinguish regular TFT from Double Up.
- [TFT Ninja composition observations](https://tft.ninja/comps) showed patch 19.2, Diamond+ on December 17. This is a dynamic, rank-filtered snapshot, not all lobbies and not evidence about this simulator.
- [Mobalytics 19.2 composition guide](https://mobalytics.gg/tft/guides/best-tft-comps) was updated December 17, 2026. It is editorial and patch-specific, not a frozen evaluation corpus.

These informed only the general distinction between investing in a smaller crew, pushing immediate strength, and saving for broader capacity. No prior-patch 19.1 samples were used and no rankings, character builds, input sequences or data have been imported. The demo seed illustrates one run, not comparative performance or TFT win probability.
