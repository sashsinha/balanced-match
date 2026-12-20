"""Matching engine shared by every public function."""

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import TypeAlias

Delimiter: TypeAlias = str | re.Pattern[str]
_Span: TypeAlias = tuple[int, int]
_Finder: TypeAlias = Callable[[int], _Span]


@dataclass(frozen=True, slots=True)
class Match:
    """The first balanced pair of delimiters found in a string.

    Attributes:
        start: Index of the first character of the opening delimiter.
        end: Index of the first character of the closing delimiter. This is
            not an exclusive slice endpoint: the closing delimiter begins here.
        pre: Text before the opening delimiter.
        body: Text between the delimiters.
        post: Text after the closing delimiter.
    """

    start: int
    end: int
    pre: str
    body: str
    post: str


def balanced(opening: Delimiter, closing: Delimiter, text: str, /) -> Match | None:
    """Find the first balanced pair of ``opening`` and ``closing`` in ``text``.

    Args:
        opening: The opening delimiter, as a non-empty string or a compiled
            ``str`` regular expression.
        closing: The closing delimiter, in the same forms as ``opening``.
        text: The string to search.

    Returns:
        The match, or ``None`` if no opening delimiter is ever closed.

    Raises:
        TypeError: If an argument has an unsupported type.
        ValueError: If a literal delimiter is empty.
    """
    spans = _locate(opening, closing, text)
    if spans is None:
        return None
    (start, body_start), (end, post_start) = spans
    return Match(
        start=start,
        end=end,
        pre=text[:start],
        body=text[body_start:end],
        post=text[post_start:],
    )


match = balanced


def match_range(
    opening: Delimiter, closing: Delimiter, text: str, /
) -> tuple[int, int] | None:
    """Find the indices of the first balanced pair, without building substrings.

    Accepts the same arguments and raises the same errors as ``balanced``.

    Returns:
        ``(start, end)``: the indices where the opening and closing delimiters
        begin, or ``None`` if no opening delimiter is ever closed.
    """
    spans = _locate(opening, closing, text)
    if spans is None:
        return None
    return spans[0][0], spans[1][0]


def _locate(
    opening: Delimiter, closing: Delimiter, text: str
) -> tuple[_Span, _Span] | None:
    """Return the spans of the selected opening and closing delimiters.

    ``text`` is read left to right as non-overlapping delimiter occurrences.
    When both delimiters occur at the same index, the longer occurrence wins;
    an equally long one closes if an opening is pending, and opens otherwise.
    A closing delimiter with nothing open is skipped. As soon as the first
    opening delimiter is closed, that pair is returned. If it is never
    closed, the closed pair with the leftmost opening delimiter is returned.
    """
    if not isinstance(text, str):
        msg = f"text must be str, not {type(text).__name__}"
        raise TypeError(msg)
    find_open = _finder(opening, text)
    find_close = _finder(closing, text)
    missing = len(text) + 1

    next_open = find_open(0)
    if next_open[0] == missing:
        return None
    next_close = find_close(0)
    pending: list[_Span] = []
    best: tuple[_Span, _Span] | None = None

    while next_close[0] != missing and (pending or next_open[0] != missing):
        if next_open[0] != next_close[0]:
            opens = next_open[0] < next_close[0]
        else:
            open_size = next_open[1] - next_open[0]
            close_size = next_close[1] - next_close[0]
            opens = open_size > close_size if open_size != close_size else not pending

        if opens:
            pending.append(next_open)
            consumed = next_open[1]
        else:
            consumed = next_close[1]
            if pending:
                opened = pending.pop()
                if not pending:
                    return opened, next_close
                if best is None or opened[0] < best[0][0]:
                    best = opened, next_close

        if next_open[0] < consumed:
            next_open = find_open(consumed)
        if next_close[0] < consumed:
            next_close = find_close(consumed)

    return best


def _finder(delimiter: Delimiter, text: str) -> _Finder:
    """Return a function giving the span of the next delimiter at or after an index.

    The returned function yields ``(len(text) + 1, len(text) + 1)`` when there
    is no further occurrence.
    """
    missing = len(text) + 1
    not_found = (missing, missing)

    if isinstance(delimiter, str):
        if not delimiter:
            msg = "delimiter must not be empty"
            raise ValueError(msg)
        size = len(delimiter)
        find = text.find

        def find_literal(pos: int) -> _Span:
            start = find(delimiter, pos)
            return not_found if start < 0 else (start, start + size)

        return find_literal

    if isinstance(delimiter, re.Pattern):
        if not isinstance(delimiter.pattern, str):
            msg = "delimiter pattern must be compiled from str, not bytes"
            raise TypeError(msg)
        search = delimiter.search
        last = len(text)

        def find_pattern(pos: int) -> _Span:
            while pos <= last and (found := search(text, pos)) is not None:
                start, end = found.span()
                if end > start:
                    return start, end
                pos = start + 1
            return not_found

        return find_pattern

    msg = f"delimiter must be str or re.Pattern[str], not {type(delimiter).__name__}"
    raise TypeError(msg)
