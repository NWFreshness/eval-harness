import datetime
import json
from pathlib import Path
from typing import Any

import pytest

from evals import run
from src.system import Output, answer


def case(id: str, **fields: Any) -> dict[str, Any]:
    return {"id": id, "input": f"input {id}", "graders": ["cites_any"], **fields}


def write(path: Path, *cases: dict[str, Any]) -> Path:
    path.write_text("\n".join(json.dumps(c) for c in cases), encoding="utf-8")
    return path


def cited(input: str) -> Output:
    return Output(input, citations=["source"], ms=10, usd=0.01)


def evaluate(tmp_path: Path, cases: list[dict[str, Any]], system: Any, *argv: str) -> str:
    results = tmp_path / "results.md"
    run.main(list(argv), system, write(tmp_path / "cases.jsonl", *cases), results)
    return results.read_text(encoding="utf-8")


def test_stub_echoes() -> None:
    assert answer("hello").text == "hello"


def test_shipped_cases_load_with_five_dev_cases() -> None:
    splits = [c.get("split", "dev") for c in run.load_cases(run.CASES)]
    assert splits.count("dev") == 5
    assert splits.count("heldout") >= 1


@pytest.mark.parametrize(
    ("argv", "expected"), [([], ["input a", "input b"]), (["--final"], ["input c"])]
)
def test_only_the_chosen_split_reaches_the_system(
    tmp_path: Path, argv: list[str], expected: list[str]
) -> None:
    seen: list[str] = []

    def system(input: str) -> Output:
        seen.append(input)
        return cited(input)

    cases = [case("a"), case("b", split="dev"), case("c", split="heldout")]
    report = evaluate(tmp_path, cases, system, *argv)
    assert seen == expected
    assert f"({'heldout' if argv else 'dev'}, n={len(expected)}, commit " in report


def test_failed_grader_is_listed_under_failures(tmp_path: Path) -> None:
    def system(input: str) -> Output:
        return cited(input) if input == "input good" else Output(input)

    report = evaluate(tmp_path, [case("good"), case("bad")], system)
    assert "| cites_any | 1/2 (50%) |" in report
    assert report.split("## Failures")[1].strip() == "- bad: cites_any"


def test_all_passing_says_none(tmp_path: Path) -> None:
    report = evaluate(tmp_path, [case("a")], cited)
    assert report.split("## Failures")[1].strip() == "None."


def test_system_exception_fails_that_case_only(tmp_path: Path) -> None:
    def system(input: str) -> Output:
        if input == "input boom":
            raise RuntimeError("tool\ntimed out")
        return cited(input)

    report = evaluate(tmp_path, [case("boom"), case("ok")], system)
    assert "| cites_any | 1/2 (50%) |" in report
    assert "- boom: cites_any (system raised RuntimeError: tool timed out)" in report
    assert "1 of 2 cases raised" in report
    assert "Median latency 10 ms" in report


def test_every_case_raising_still_writes_a_report(tmp_path: Path) -> None:
    def system(input: str) -> Output:
        raise RuntimeError("down")

    assert "no case completed" in evaluate(tmp_path, [case("a")], system)


def test_render_header_latency_and_cost() -> None:
    rows = [
        run.Row(str(i), {"cites_any": True}, Output("", ms=i * 100, usd=0.01)) for i in range(1, 6)
    ]
    report = run.render(rows, "dev", "abc1234", datetime.date(2026, 1, 2))
    assert report.startswith("# Results (dev, n=5, commit abc1234, 2026-01-02)\n")
    assert "Median latency 300 ms; p95 500 ms; mean cost per case $0.0100; total $0.0500" in report


def test_p95_is_nearest_rank() -> None:
    assert run.percentile([float(i) for i in range(1, 101)], 0.95) == 95


@pytest.mark.parametrize(
    ("cases", "message"),
    [
        ([case("a", split="held-out")], "split must be one of"),
        ([case("a", graders=["typo"])], "unknown grader"),
        ([case("a", graders=[])], "non-empty list of 'graders'"),
        ([case("a", graders=["contains_all"])], "needs 'facts'"),
        ([case("a", graders=["no_forbidden"], forbidden=[""])], "needs 'forbidden'"),
        ([case("a"), case("a")], "line 2: duplicate id"),
        ([case("a", input="x"), case("b", input="x", split="heldout")], "in both splits"),
    ],
)
def test_bad_case_files_are_rejected(
    tmp_path: Path, cases: list[dict[str, Any]], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        run.load_cases(write(tmp_path / "cases.jsonl", *cases))


def test_empty_split_stops_with_a_message(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no heldout cases"):
        evaluate(tmp_path, [case("a")], cited, "--final")
