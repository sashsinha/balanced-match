import re

from hypothesis import example, given
from hypothesis import strategies as st

from balanced_match import Match, balanced, match_range

ALPHABET = "{}()<>ab|"


def oracle(opening: str, closing: str, text: str) -> tuple[int, int] | None:
    """Reference implementation of the documented rules, written for clarity.

    Walks every index with ``str.startswith``, collects every closed pair, and
    only then applies the selection rule.
    """
    pending: list[int] = []
    pairs: list[tuple[int, int]] = []
    first_opening: int | None = None
    i = 0
    while i < len(text):
        is_open = text.startswith(opening, i)
        is_close = text.startswith(closing, i)
        if is_open and is_close:
            if len(opening) == len(closing):
                is_open = not pending
            else:
                is_open = len(opening) > len(closing)
            is_close = not is_open
        if is_open:
            if first_opening is None:
                first_opening = i
            pending.append(i)
            i += len(opening)
        elif is_close:
            if pending:
                pairs.append((pending.pop(), i))
            i += len(closing)
        else:
            i += 1
    for pair in pairs:
        if pair[0] == first_opening:
            return pair
    return min(pairs, default=None)


delimiters = st.text(alphabet=ALPHABET, min_size=1, max_size=3)
texts = st.text(alphabet=ALPHABET, max_size=40)


def check_invariants(
    opening: str | re.Pattern[str],
    closing: str | re.Pattern[str],
    text: str,
    result: Match,
) -> None:
    assert 0 <= result.start < result.end < len(text)
    assert result.pre == text[: result.start]
    open_end = result.end - len(result.body)
    close_end = len(text) - len(result.post)
    assert result.start < open_end <= result.end < close_end <= len(text)
    opened = text[result.start : open_end]
    closed = text[result.end : close_end]
    assert result.pre + opened + result.body + closed + result.post == text
    for delimiter, start, found in (
        (opening, result.start, opened),
        (closing, result.end, closed),
    ):
        if isinstance(delimiter, str):
            assert found == delimiter
        else:
            occurrence = delimiter.match(text, start)
            assert occurrence is not None
            assert occurrence.group() == found


@given(delimiters, delimiters, texts)
@example("{", "}", "{{a}")
@example("<?", "?>", "pre<?>post")
@example("aa", "aa", "aaaaa")
@example("<", "</", "<a</a")
@example("ab", "xa", "xab")
def test_matches_reference_oracle(opening: str, closing: str, text: str) -> None:
    assert match_range(opening, closing, text) == oracle(opening, closing, text)


@given(delimiters, delimiters, texts)
def test_result_invariants(opening: str, closing: str, text: str) -> None:
    result = balanced(opening, closing, text)
    spans = match_range(opening, closing, text)
    if result is None:
        assert spans is None
    else:
        assert spans == (result.start, result.end)
        check_invariants(opening, closing, text, result)


@given(delimiters, delimiters, texts)
def test_escaped_regex_behaves_like_literal(
    opening: str, closing: str, text: str
) -> None:
    escaped = (re.compile(re.escape(opening)), re.compile(re.escape(closing)))
    assert balanced(*escaped, text) == balanced(opening, closing, text)


PATTERNS = ["", "a*", "a+", "a*?", "|a", r"\b", "(?=a)", "(?<=a)b", "[ab]", "a|ab"]


@given(
    st.sampled_from(PATTERNS),
    st.sampled_from([*PATTERNS, r"\)"]),
    st.text(alphabet="ab()", max_size=30),
)
def test_regex_delimiters_terminate_and_report_real_occurrences(
    opening: str, closing: str, text: str
) -> None:
    patterns = re.compile(opening), re.compile(closing)
    result = balanced(*patterns, text)
    if result is not None:
        check_invariants(*patterns, text, result)


def nested(depth: int) -> st.SearchStrategy[str]:
    filler = st.text(alphabet="xy ", max_size=3)
    if depth == 0:
        return filler
    group = st.builds(lambda inner: "{" + inner + "}", nested(depth - 1))
    return st.lists(st.one_of(filler, group), max_size=4).map("".join)


@given(
    st.text(alphabet="xy ", max_size=5),
    nested(6),
    st.text(alphabet="xy{} ", max_size=10),
)
def test_well_formed_structure_is_matched_exactly(
    pre: str, body: str, post: str
) -> None:
    text = pre + "{" + body + "}" + post
    assert balanced("{", "}", text) == Match(
        start=len(pre),
        end=len(pre) + 1 + len(body),
        pre=pre,
        body=body,
        post=post,
    )


@given(st.integers(min_value=1, max_value=2_000), st.integers(min_value=0, max_value=5))
def test_deep_nesting_with_unclosed_prefix(depth: int, extra: int) -> None:
    text = "(" * (depth + extra) + ")" * depth
    assert match_range("(", ")", text) == (extra, 2 * depth + extra - 1)
