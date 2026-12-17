# Status

Update this after every change.

## Works

- `make eval` runs the five dev cases; `make eval -- --final` runs only the held-out ones.
- `make check` runs ruff, pyright and pytest, locally and in CI on every push.

## Next

- Replace the echo stub in `src/system.py` and the sample cases in `evals/cases.jsonl`.
- Fill in the README, starting with the headline.

## Known problems

- The sample results show two failures on purpose: the stub cites nothing and can't refuse.
- The harness runs one system at a time and overwrites `evals/results.md`. Copy the baseline's
  numbers into the README table before the next run.
- Latency and cost are whatever `answer` reports in `ms` and `usd`.
