"""Run the evaluation set against src.system.answer and write evals/results.md.

python -m evals.run           dev split
python -m evals.run --final   held-out split only
"""

import argparse
import datetime
import json
import math
import statistics
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from evals.graders import GRADERS, REQUIRED_FIELDS, Case
from src.system import Output, answer

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases.jsonl"
RESULTS = ROOT / "evals" / "results.md"
SPLITS = ("dev", "heldout")


@dataclass
class Row:
    id: str
    grades: dict[str, bool]
    output: Output | None  # None when the system raised
    error: str = ""

    @property
    def failed(self) -> list[str]:
        return [name for name, passed in self.grades.items() if not passed]


def check_case(case: Case) -> None:
    """Reject mistakes that would otherwise skew the score without any sign of it."""
    if not isinstance(case.get("id"), str) or not case["id"]:
        raise ValueError("needs a non-empty string 'id'")
    if "input" not in case:
        raise ValueError("needs an 'input'")
    if case.get("split", "dev") not in SPLITS:
        raise ValueError(f"split must be one of {SPLITS}, got {case['split']!r}")
    if not isinstance(case.get("graders"), list) or not case["graders"]:
        raise ValueError("needs a non-empty list of 'graders'")
    for name in case["graders"]:
        if name not in GRADERS:
            raise ValueError(f"unknown grader {name!r}; known: {sorted(GRADERS)}")
        wanted = REQUIRED_FIELDS.get(name)
        if wanted is None:
            continue
        values = case.get(wanted)
        if (
            not isinstance(values, list)
            or not values
            or not all(isinstance(v, str) and v.strip() for v in values)
        ):
            raise ValueError(f"{name} needs '{wanted}': a non-empty list of non-blank strings")


def load_cases(path: Path) -> list[Case]:
    cases: list[Case] = []
    ids: set[str] = set()
    split_of_input: dict[str, str] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
            if not isinstance(case, dict):
                raise ValueError("must be a JSON object")
            check_case(case)
            if case["id"] in ids:
                raise ValueError(f"duplicate id {case['id']!r}")
            split = case.get("split", "dev")
            key = json.dumps(case["input"], sort_keys=True)
            if split_of_input.setdefault(key, split) != split:
                raise ValueError("the same input is in both splits, so the held-out set leaks")
        except ValueError as error:
            raise ValueError(f"{path.name} line {number}: {error}") from error
        ids.add(case["id"])
        cases.append(case)
    return cases


def run_case(case: Case, system: Callable[..., Output]) -> Row:
    """Grade one case. If the system raises, every grader fails and the run goes on."""
    try:
        output = system(case["input"])
    except Exception as error:
        return Row(
            id=case["id"],
            grades=dict.fromkeys(case["graders"], False),
            output=None,
            error=" ".join(f"{type(error).__name__}: {error}".split()),
        )
    return Row(
        id=case["id"],
        grades={name: bool(GRADERS[name](case, output)) for name in case["graders"]},
        output=output,
    )


def percentile(values: list[float], fraction: float) -> float:
    """Nearest-rank percentile: with few values, p95 is the slowest one."""
    return sorted(values)[math.ceil(fraction * len(values)) - 1]


def share(hits: list[bool]) -> str:
    if not hits:
        return "n/a"
    return f"{sum(hits)}/{len(hits)} ({100 * sum(hits) / len(hits):.0f}%)"


def render(rows: list[Row], split: str, commit: str, date: datetime.date) -> str:
    lines = [
        f"# Results ({split}, n={len(rows)}, commit {commit}, {date})",
        "",
        "| Grader | Passed |",
        "|---|---|",
    ]
    for name in GRADERS:
        lines.append(f"| {name} | {share([r.grades[name] for r in rows if name in r.grades])} |")
    lines += [f"| **Every grader in the case** | {share([not r.failed for r in rows])} |", ""]

    outputs = [r.output for r in rows if r.output is not None]
    if outputs:
        ms = [o.ms for o in outputs]
        usd = [o.usd for o in outputs]
        lines.append(
            f"Median latency {statistics.median(ms):.0f} ms; p95 {percentile(ms, 0.95):.0f} ms; "
            f"mean cost per case ${statistics.mean(usd):.4f}; total ${sum(usd):.4f}"
        )
    else:
        lines.append("Latency and cost: n/a, no case completed")
    errors = len(rows) - len(outputs)
    if errors:
        lines.append(f"\n{errors} of {len(rows)} cases raised; latency and cost exclude them.")

    lines += ["", "## Failures", ""]
    failures = [r for r in rows if r.failed]
    for row in failures:
        detail = f" (system raised {row.error})" if row.error else ""
        lines.append(f"- {row.id}: {', '.join(row.failed)}{detail}")
    if not failures:
        lines.append("None.")
    return "\n".join(lines) + "\n"


def git_commit() -> str:
    """Short commit, marked when files other than results.md differ from it."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        commit = git("rev-parse", "--short", "HEAD")
        changed = git("status", "--porcelain", "--", ".", ":(exclude)evals/results.md")
    except (OSError, subprocess.CalledProcessError):
        return "none"
    return f"{commit} + uncommitted changes" if changed else commit


def main(
    argv: list[str] | None = None,
    system: Callable[..., Output] = answer,
    cases_path: Path = CASES,
    results_path: Path = RESULTS,
) -> None:
    parser = argparse.ArgumentParser(description="Run the evaluation set.")
    parser.add_argument("--final", action="store_true", help="run only the held-out split")
    split = "heldout" if parser.parse_args(argv).final else "dev"

    try:
        cases = [c for c in load_cases(cases_path) if c.get("split", "dev") == split]
    except ValueError as error:
        raise SystemExit(str(error)) from error
    if not cases:
        raise SystemExit(f"no {split} cases in {cases_path}")

    commit = git_commit()
    rows = [run_case(case, system) for case in cases]
    report = render(rows, split, commit, datetime.date.today())
    results_path.write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
