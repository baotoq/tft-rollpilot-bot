# Arena Live · RC8

An eight-entrant fictional simulation, not a TFT client, advisor or replay. No account, captures, imported boards or real-match data. Only Arena v2's existing policies and deterministic event streams are used.

## Run

With Python 3.12, from the folder containing `play.py`:

```sh
python3 play.py
```

On Windows use `py -3.12 play.py`. The launcher only uses Python's standard library. If you installed the full RC8 package, `rollpilot arena-live` works too. Open the printed URL in **one tab on the same computer** with JavaScript enabled. Keep the terminal open. Ctrl+C shuts down the server.

## Practice

1. Pick Tempo, Forge or Expand and a seed (integer 0–4294967295). **Tập từng vòng** starts at round zero. Consider Pilot's HP, power and shards. Would you spend or save?
2. **Vòng kế** computes a single round, showing Pilot's spending, reserve target, stopping reason and remaining shards. Your guess is not entered, scored or saved. Review the history below.
3. **Tiếp tục** resumes automatic play. **Tạm dừng** pauses between rounds. **Tự chơi** starts a fresh automatic match. The speed selector sets the delay between requests; background tabs may slow down.
4. **Dừng** ends an unfinished match without inventing a result. **Chơi lại** starts over; keep the seed and style for the same match, or change them for a different one.

If Pilot is eliminated, their last decision and counters freeze while rivals continue. Placement is only shown when one entrant remains or round 12 is resolved. A bye is not a win or a loss.

## Local session

The server binds to a random port on 127.0.0.1. Do not forward the port or share the random URL. It serves a single embedded page and accepts only bounded same-origin JSON commands at its matching path. No files, uploads, public listener or external requests. One in-memory match per launcher; starting another invalidates the previous session. Reloading the page does not restore progress.

Start allocates a lazy generator. Each accepted step advances it once. A run ID and round counter reject duplicate or stale steps. No background loop on the server: pausing or closing the page stops further requests. Stopping the match or exiting the launcher releases the generator. The existing batch simulator consumes the same generator; saved replay and v1 behavior are unchanged.

## Verify

```sh
uv sync --locked --python 3.12
uv run --locked pytest -q tests/contract/test_arena_live.py
```

Optional UI smoke test with Node.js, Playwright, Chromium and the installed CLI on PATH:

```sh
node scripts/arena_live_smoke.cjs
```

Use `ROLLPILOT_CLI` or `CHROMIUM_PATH` for non-default paths. The check compares the final result with `simulate --rules v2 --style tempo --seed 42`, verifies no requests while paused, and checks mobile and desktop layouts.
