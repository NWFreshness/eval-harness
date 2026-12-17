"""The system under test. Replace the body of `answer`; keep its signature and Output."""

import sys
import time
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Output:
    text: str
    citations: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    ms: float = 0.0
    usd: float = 0.0


def answer(input: str) -> Output:
    """Stub: echoes the input, cites nothing, calls no tools and costs nothing."""
    start = time.perf_counter()
    text = input
    return Output(text=text, ms=(time.perf_counter() - start) * 1000)


if __name__ == "__main__":
    print(answer(" ".join(sys.argv[1:])))
