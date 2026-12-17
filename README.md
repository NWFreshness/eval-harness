# [Project name]

[What it does, for whom, in one sentence.] [One measured result] on a [n]-case test set
([baseline]: [its result]). [How often it correctly refuses or hands off.]

> This is the template. Replace everything in square brackets, then delete this note.
> The sample cases and the echo stub in `src/system.py` are placeholders too.

## Video

[90-second video or GIF, on a realistic input.]

## Run it

Try it live: [URL, public or fictional data only]

Or locally, with [uv](https://docs.astral.sh/uv/) and make:

```sh
make demo               # one example; or: make demo INPUT="your question"
make eval               # dev cases, writes evals/results.md
make eval -- --final    # held-out cases only; save this for the end
make check              # lint, types, tests
```

## Results

[One line: what the test set covers and how it was graded.]

| | This system | [Baseline] |
|---|---|---|
| Fully correct (n=[n]) | [x%] | [x%] |
| Every claim cited | [x%] | [x%] |
| Median latency | [x s] | [x s] |
| Cost per run | [$x] | [$x] |

Held-out set (n=[n]): [x%] fully correct. Full report with every failing case:
[evals/results.md](evals/results.md).

## Architecture

[Diagram, then a short paragraph following one request through it. Name the stack in one line.]

## Decisions

[One line per record: the choice and the main reason.]

- [0000: template](docs/decisions/0000-template.md)

Write-up: [link to the post about the hardest problem and how you solved it.]

## Cost and limits

- **Cost:** [per run, and per month at a realistic volume]
- **Latency:** [median and p95]
- **Known failures:** [the cases it still gets wrong, and why]
- **Don't use it for:** [where it is the wrong tool]
- **Data:** [public or fictional, and where it came from]
