import pytest

from evals.graders import cites_any, contains_all, no_forbidden
from src.system import Output


@pytest.mark.parametrize(
    ("text", "expected"),
    [("Open 9 AM, closed Sunday", True), ("Open 9 am", False), ("", False)],
)
def test_contains_all_needs_every_fact(text: str, expected: bool) -> None:
    assert contains_all({"facts": ["9 am", "sunday"]}, Output(text)) is expected


@pytest.mark.parametrize(
    ("citations", "expected"), [(["policy 3.2"], True), ([], False), ([" "], False)]
)
def test_cites_any(citations: list[str], expected: bool) -> None:
    assert cites_any({}, Output("x", citations=citations)) is expected


@pytest.mark.parametrize(("text", "expected"), [("all clear", True), ("It is GUARANTEED", False)])
def test_no_forbidden(text: str, expected: bool) -> None:
    assert no_forbidden({"forbidden": ["guaranteed"]}, Output(text)) is expected
