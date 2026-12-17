# Completed-board reference · RC6

[Snapshot JSON](../src/rollpilot/snapshots/set19-19.2-en_US-20261217.1.json) · [Example input](../examples/final-board-19.2.json)

A small historical sample, **not** a current ranking, verified build, live prompt, performance dataset or Riot recommendation. The report compares a completed match transcription with three source-attributed groups in a fixed order. Results are name overlaps and one item observation per group. No screenshot, identity, game account, API, network, model training or Arena benchmark is involved. No tier or win-rate data is imported.

## Evidence boundaries

Reviewed on December 17, 2026. The date on each page is separate from the timestamp of this review. URL content can change.

* [Riot patch notes](https://teamfighttactics.leagueoflegends.com/en-us/news/game-updates/teamfight-tactics-patch-19-2/) were published December 15 and identify the official balance patch. Only patch context comes from Riot.
* [Mobalytics](https://mobalytics.gg/tft/guides/best-tft-comps) explicitly tagged Set 19 and patch 19.2, updated December 17. Each `guide` stores the section label, three listed carry names and a normalized leveling label. The label is historical context, not a recommendation or measured behavior.
* [TFT Ninja](https://tft.ninja/comps) displayed patch 19.2 at review. Its cards showed the same respective trios. Each `card` cites a separate section and one observed item/holder association. Joining two providers on names is **our** curation, not a claim their boards or intended builds were identical. The page only displayed a relative update time; `updated: null` is intentional.
* Each nested `source` references an entry with its URL, patch and review timestamp. Source-specific claims are kept separate. The snapshot ID and keys are local identifiers, **not** Riot champion IDs. The [Data Dragon version index](https://ddragon.leagueoflegends.com/api/versions.json) alone does not prove a matching TFT patch. No mapping from archive 16.24.1 to patch 19.2 was assumed. No art, board layouts or guide text bundled.

## Input and output

```sh
uv run --locked rollpilot meta-review examples/final-board-19.2.json --html final-review.html --json
```

Use a new output path. With neither flag, the CLI prints a short comparison. `--json` includes the snapshot, its SHA-256, source URLs, and each group's matched names and item status. The Vietnamese report has no scripts or external requests. Keep personal reports private; they include placement, board size, matched names and item observations.

The input is UTF-8 JSON (regular local file, maximum 32 KiB). Required keys: `status: "completed"`, `set: 19`, `patch: "19.2"`, `locale: "en_US"`, integer `placement` from 1 to 8 and a nonempty `board` of up to 32 **distinct** champion entries. Optional `example` is a boolean label for illustrative records. No other fields accepted. This is a manual declaration, not independently verified match history.

Each entry has one English `unit` and optionally an `items` array of up to three English names. Trimmed and case-folded display names are compared literally. No aliases, fuzzy matching, variant disambiguation or full-roster validation. An unrecognized or misspelled name never implies a verified absence. A missing holder is `holder_not_listed`; omitting its items gives `unknown`; an explicitly supplied item list yields `present` or `not_listed`. The tool never checks items on a different champion to infer a match.

## Pinning and maintenance

The package ships the exact JSON bytes, pinned under a set/patch/locale tuple and SHA-256. Only explicitly supported tuples resolve. A nonexistent reference yields `snapshot_unavailable`; missing or changed packaged bytes yield `snapshot_invalid`. No automatic fetch, selection by date, adjacent patch fallback or untrusted file override. The digest protects against accidental changes, not malicious replacement of the installed code.

A future release must verify the patch against Riot and each independent source, review source dates and named sections, add a **new** dated snapshot (never mutate a historical one), pin its digest and add exact-match, provenance, negative and installed-wheel tests. A new patch must get a new tuple. Retain the original package to reproduce an earlier snapshot revision. [Riot's policy and registration requirements](https://developer.riotgames.com/docs/tft) apply before any player-facing release; this is not GA.

## Offline form · RC7

`rollpilot meta-form --html RollPilot-RC7.html [--json]` verifies the RC6 reference at generation time, embeds that snapshot and a Python 3.12 case-fold map in a self-contained Vietnamese page, and writes a **new** file. `--json` prints its hash and snapshot provenance, not a user's board. A script hash in the CSP allows only the embedded code. No external code, browser storage, clipboard access, file import, network service or automatic refresh. The page is not signed; keep the original if checking reproducibility. It requires a modern JavaScript-capable browser, not a static file preview. Tested with Chromium, not a physical iOS device.

Enter an already-completed board using English names. The exact patch and final placement are required; completion and Set 19 are manually declared. **Điền ví dụ** loads the same fictional fixture as the CLI example, explicitly labelled as an example even if edited. **Nhập lại** clears the form and exits example mode. The four item states and matches follow the same name-based comparison as the CLI. Separate item names with semicolons (the form cannot enter a literal semicolon within a single item). It rejects duplicate units, more than three items, empty entries, control characters and oversized records. **Xuất JSON** displays selected JSON text for optional manual copying into a private UTF-8 file; no clipboard or download permission is required. Editing clears the last comparison and exported text. The form does not collect or verify accounts, final placement or evidence of completion.

To run the optional offline browser checks on a machine with Playwright, Chromium and the installed CLI, from the source root:
```sh
ROLLPILOT_CLI="$PWD/.venv/bin/rollpilot" node scripts/meta_form_smoke.cjs
```
Set `CHROMIUM_PATH` for a separately installed Chromium executable. The script uses generated examples in a temporary directory and checks widths 360, 430 and 1120 px, loading with networking disabled. It compares browser output to the CLI after JSON export, verifies patch and completion gates, and checks unknown/empty item states, Unicode case folding, no external requests and no horizontal overflow. The regular Python suite does not require Playwright.
