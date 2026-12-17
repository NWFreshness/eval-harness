"""Code graders. Each takes (case, output) and returns True if the output passes.

To add one, write the function and register it in GRADERS. If it reads a field from the
case, list that field in REQUIRED_FIELDS so a case that forgets it is rejected at load time
instead of passing without checking anything.
"""

from collections.abc import Callable
from typing import Any

from src.system import Output

Case = dict[str, Any]
Grader = Callable[[Case, Output], bool]


def contains_all(case: Case, output: Output) -> bool:
    """Every required fact appears in the text (case-insensitive substring match)."""
    text = output.text.casefold()
    return all(fact.casefold() in text for fact in case["facts"])


def cites_any(case: Case, output: Output) -> bool:
    """At least one non-blank citation. It does not check that the source exists."""
    return any(citation.strip() for citation in output.citations)


def no_forbidden(case: Case, output: Output) -> bool:
    """None of the forbidden strings appear in the text (case-insensitive)."""
    text = output.text.casefold()
    return not any(term.casefold() in text for term in case["forbidden"])


GRADERS: dict[str, Grader] = {
    "contains_all": contains_all,
    "cites_any": cites_any,
    "no_forbidden": no_forbidden,
}

# Grader name -> case field it needs, a non-empty list of non-blank strings.
REQUIRED_FIELDS: dict[str, str] = {
    "contains_all": "facts",
    "no_forbidden": "forbidden",
}
