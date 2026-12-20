"""Reproducible micro-benchmarks for balanced-match.

Run with ``uv run python benchmarks/bench.py``. Each case reports the best of
several ``timeit`` repeats, divided by the number of calls per repeat.
"""

import platform
import re
import sys
import timeit
from collections.abc import Callable

from balanced_match import balanced, match_range

Case = tuple[str, Callable[[], object]]


def cases(n: int) -> list[Case]:
    no_match = "x" * n
    match_at_end = "x" * (n - 3) + "{y}"
    half = n // 2
    deep = "{" * half + "}" * half
    adjacent = "{" + "{}" * (n // 2)
    malformed = "{" * half + "}" * (half - 1)
    closers = "}" * n
    tags = "<b>" * (n // 7) + "</b>" * (n // 7)
    words = "begin " * (n // 10) + "end " * (n // 10)
    begin, end = re.compile(r"\bbegin\b"), re.compile(r"\bend\b")
    return [
        ("no match", lambda: balanced("{", "}", no_match)),
        ("match at end", lambda: balanced("{", "}", match_at_end)),
        ("deeply nested", lambda: balanced("{", "}", deep)),
        ("many adjacent pairs, unclosed", lambda: balanced("{", "}", adjacent)),
        ("malformed, unclosed outer", lambda: balanced("{", "}", malformed)),
        ("closers only, no opener", lambda: balanced("{", "}", closers)),
        ("multi-character, nested", lambda: balanced("<b>", "</b>", tags)),
        ("regex delimiters, nested", lambda: match_range(begin, end, words)),
        ("regex delimiters, no match", lambda: match_range(begin, end, no_match)),
    ]


def best_seconds(func: Callable[[], object]) -> float:
    timer = timeit.Timer(func)
    number, _ = timer.autorange()
    return min(timer.repeat(repeat=5, number=number)) / number


def main() -> None:
    print(f"Python {platform.python_version()} ({platform.python_implementation()})")
    print(f"{platform.platform()}, {platform.machine()}")
    print()

    short = "if (a) { b { c } } else { d }"
    for label, func in [
        ("balanced, short string", lambda: balanced("{", "}", short)),
        ("match_range, short string", lambda: match_range("{", "}", short)),
    ]:
        print(f"{label:<32} {best_seconds(func) * 1e6:10.2f} us")
    print()

    sizes = [int(arg) for arg in sys.argv[1:]] or [10_000, 100_000, 1_000_000]
    print(f"{'case':<32}" + "".join(f"{f'n={n:,}':>16}" for n in sizes))
    table = {n: cases(n) for n in sizes}
    for row, (label, _) in enumerate(table[sizes[0]]):
        timings = [best_seconds(table[n][row][1]) * 1e3 for n in sizes]
        print(f"{label:<32}" + "".join(f"{t:>13.3f} ms" for t in timings))


if __name__ == "__main__":
    main()
