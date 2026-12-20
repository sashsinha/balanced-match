import dataclasses
import re
import sys

import pytest

import balanced_match
from balanced_match import Match, balanced, match, match_range


def m(start: int, end: int, pre: str, body: str, post: str) -> Match:
    return Match(start=start, end=end, pre=pre, body=body, post=post)


class TestPublicApi:
    def test_all_lists_exactly_the_public_api(self) -> None:
        assert sorted(balanced_match.__all__) == [
            "Match",
            "balanced",
            "match",
            "match_range",
        ]

    def test_readme_example(self) -> None:
        result = balanced("{", "}", "before{outer{inner}}after")
        assert result is not None
        assert result.start == 6
        assert result.end == 19
        assert result.pre == "before"
        assert result.body == "outer{inner}"
        assert result.post == "after"

    def test_match_is_an_alias_of_balanced(self) -> None:
        assert match is balanced

    def test_match_range_returns_a_plain_tuple(self) -> None:
        assert match_range("{", "}", "a{b}c") == (1, 3)
        assert type(match_range("{", "}", "a{b}c")) is tuple

    def test_match_is_immutable(self) -> None:
        result = m(0, 1, "", "", "")
        with pytest.raises(dataclasses.FrozenInstanceError):
            result.start = 5  # type: ignore[misc]

    def test_match_is_slotted(self) -> None:
        assert not hasattr(m(0, 1, "", "", ""), "__dict__")

    def test_match_equality_and_hash(self) -> None:
        assert m(0, 1, "", "", "") == m(0, 1, "", "", "")
        assert hash(m(0, 1, "", "", "")) == hash(m(0, 1, "", "", ""))

    def test_arguments_are_positional_only(self) -> None:
        with pytest.raises(TypeError):
            balanced(opening="{", closing="}", text="{}")  # type: ignore[call-arg]


class TestUpstreamVectors:
    """Cases from upstream test/test.ts and README at v5.0.2."""

    @pytest.mark.parametrize(
        ("opening", "closing", "text", "expected"),
        [
            ("{", "}", "pre{in{nest}}post", m(3, 12, "pre", "in{nest}", "post")),
            ("{", "}", "{{{{{{{{{in}post", m(8, 11, "{{{{{{{{", "in", "post")),
            ("{", "}", "pre{body{in}post", m(8, 11, "pre{body", "in", "post")),
            ("{", "}", "pre{in}po}st", m(3, 6, "pre", "in", "po}st")),
            ("{", "}", "pre}{in{nest}}post", m(4, 13, "pre}", "in{nest}", "post")),
            (
                "{",
                "}",
                "pre{body}between{body2}post",
                m(3, 8, "pre", "body", "between{body2}post"),
            ),
            (
                "<b>",
                "</b>",
                "pre<b>in<b>nest</b></b>post",
                m(3, 19, "pre", "in<b>nest</b>", "post"),
            ),
            (
                "<b>",
                "</b>",
                "pre</b><b>in<b>nest</b></b>post",
                m(7, 23, "pre</b>", "in<b>nest</b>", "post"),
            ),
            ("{{{", "}}", "pre{{{in}}}post", m(3, 8, "pre", "in", "}post")),
            (
                "{",
                "}",
                "pre{{first}in{second}post",
                m(4, 10, "pre{", "first", "in{second}post"),
            ),
            ("___", "___", "PRE ___BODY___ POST", m(4, 11, "PRE ", "BODY", " POST")),
            ("{", "}", "pre{in{nested}}post", m(3, 14, "pre", "in{nested}", "post")),
            (
                "{",
                "}",
                "pre{first}between{second}post",
                m(3, 9, "pre", "first", "between{second}post"),
            ),
            ("{", "}", "{{a}", m(1, 3, "{", "a", "")),
            ("{", "}", "{a}}", m(0, 2, "", "a", "}")),
        ],
    )
    def test_literal(
        self, opening: str, closing: str, text: str, expected: Match
    ) -> None:
        assert balanced(opening, closing, text) == expected
        assert match_range(opening, closing, text) == (expected.start, expected.end)

    @pytest.mark.parametrize("text", ["nope", "{nope", "nope}"])
    def test_no_match(self, text: str) -> None:
        assert balanced("{", "}", text) is None
        assert match_range("{", "}", text) is None

    @pytest.mark.parametrize(
        ("opening", "closing", "text"),
        [
            (re.compile(r"\{"), re.compile(r"\}"), "nope"),
            (re.compile(r"\{"), "}", "no opening}"),
            ("{", re.compile(r"\}"), "{no closing"),
            (re.compile(r"\{$"), "}", "{a}{"),
            (re.compile(r"\bif\b"), re.compile(r"\bend\b"), "gift x end if"),
        ],
    )
    def test_regex_no_match(
        self, opening: str | re.Pattern[str], closing: str | re.Pattern[str], text: str
    ) -> None:
        assert balanced(opening, closing, text) is None

    def test_regex_whitespace_delimiters(self) -> None:
        result = balanced(
            re.compile(r"\s+\{\s+"),
            re.compile(r"\s+\}\s+"),
            "pre  {   in{nest}   }  post",
        )
        assert result == m(3, 17, "pre", "in{nest}", "post")

    def test_regex_lookbehind_sees_text_before_the_search_position(self) -> None:
        result = balanced(re.compile(r"(?<=x)a"), "b", "ab xa-b")
        assert result == m(4, 6, "ab x", "-", "")


class TestDeliberateDeviationsFromUpstream:
    def test_delimiters_never_overlap(self) -> None:
        # Upstream reports start=3, end=4, letting "<?" and "?>" share the "?".
        assert balanced("<?", "?>", "pre<?>post") is None
        assert balanced("<?", "?>", "pre<??>post") == m(3, 5, "pre", "", "post")

    def test_self_overlapping_openers_are_read_left_to_right(self) -> None:
        # Upstream counts openers at both index 3 and 4 and returns end=9.
        assert balanced("{{", "}}", "pre{{{in}}}post") == m(3, 8, "pre", "{in", "}post")

    def test_identical_delimiters_do_not_overlap(self) -> None:
        # Upstream returns (0, 1) for "aaaa" and "aa".
        assert match_range("aa", "aa", "aaaa") == (0, 2)
        assert balanced("aa", "aa", "aaa") is None

    def test_regex_delimiters_are_matched_at_every_occurrence(self) -> None:
        # Upstream turns the first regex match ("1") into a literal, so "2" is
        # not an opener there and it returns start=0, end=7.
        result = balanced(re.compile(r"\d"), ";", "1 a 2 b; c;")
        assert result == m(0, 10, "", " a 2 b; c", "")


class TestLiteralDelimiters:
    def test_empty_text(self) -> None:
        assert balanced("{", "}", "") is None

    def test_delimiters_absent(self) -> None:
        assert balanced("(", ")", "no parentheses here") is None

    def test_empty_body(self) -> None:
        assert balanced("{", "}", "a{}b") == m(1, 2, "a", "", "b")

    def test_whole_string(self) -> None:
        assert balanced("[", "]", "[x]") == m(0, 2, "", "x", "")

    def test_adjacent_matches_return_the_first(self) -> None:
        assert balanced("(", ")", "()()()") == m(0, 1, "", "", "()()")

    def test_separate_matches_return_the_first(self) -> None:
        assert match_range("(", ")", "a(b)c(d)e") == (1, 3)

    def test_closing_only(self) -> None:
        assert balanced("{", "}", "}}}") is None

    def test_opening_only(self) -> None:
        assert balanced("{", "}", "{{{") is None

    def test_closing_before_opening(self) -> None:
        assert balanced("{", "}", "}{") is None

    def test_unmatched_closers_before_the_first_opener_are_skipped(self) -> None:
        assert balanced("(", ")", "))(a)") == m(2, 4, "))", "a", "")

    def test_unclosed_outer_returns_leftmost_closed_pair(self) -> None:
        assert match_range("{", "}", "{x{{a}b}{c}") == (2, 7)

    def test_unclosed_outer_prefers_enclosing_pair_over_earlier_inner(self) -> None:
        assert match_range("{", "}", "{{a{b}c}") == (1, 7)

    def test_deep_unclosed_prefix(self) -> None:
        assert match_range("(", ")", "(" * 50 + "x)") == (49, 51)

    def test_multi_character_delimiters(self) -> None:
        assert balanced("<!--", "-->", "a<!--b<!--c-->d-->e") == m(
            1, 15, "a", "b<!--c-->d", "e"
        )

    def test_extracting_tag_content(self) -> None:
        html = "<div><p>Hello <p>nested</p></p></div>"
        result = balanced("<p>", "</p>", html)
        assert result is not None
        assert result.body == "Hello <p>nested</p>"

    def test_identical_delimiters_do_not_nest(self) -> None:
        assert balanced('"', '"', 'say "hi" and "bye"') == m(
            4, 7, "say ", "hi", ' and "bye"'
        )

    def test_identical_delimiters_unpaired(self) -> None:
        assert balanced("|", "|", "a|b") is None

    def test_shared_prefix_longer_delimiter_wins(self) -> None:
        assert balanced("<", "</", "<a</a") == m(0, 2, "", "a", "a")
        assert balanced("</", "<", "</a<a") == m(0, 3, "", "a", "a")

    def test_closing_contains_opening(self) -> None:
        assert balanced("a", "ab", "a ab") == m(0, 2, "", " ", "")

    def test_opening_overlaps_following_closing(self) -> None:
        assert balanced("ab", "bc", "abc bc") == m(0, 4, "", "c ", "")

    def test_closer_consumed_before_overlapping_opener(self) -> None:
        assert balanced("ab", "xa", "xab") is None

    def test_multiline(self) -> None:
        text = "def f():\n    {\n        x\n    }\n"
        result = balanced("{", "}", text)
        assert result is not None
        assert result.body == "\n        x\n    "
        assert result.post == "\n"

    def test_str_subclass(self) -> None:
        class Text(str):
            __slots__ = ()

        assert match_range(Text("{"), Text("}"), Text("{x}")) == (0, 2)


class TestUnicode:
    def test_indices_are_code_points(self) -> None:
        text = "😀{é}"
        assert match_range("{", "}", text) == (1, 3)
        assert text[1] == "{"

    def test_non_ascii_delimiters(self) -> None:
        assert balanced("«", "»", "a«b«c»d»e") == m(1, 7, "a", "b«c»d", "e")

    def test_emoji_delimiters(self) -> None:
        assert balanced("👉", "👈", "👉👉x👈👈!") == m(0, 4, "", "👉x👈", "!")

    def test_astral_characters_count_as_one_index(self) -> None:
        # JavaScript would report (2, 4) because 😀 is two UTF-16 code units.
        assert match_range("{", "}", "😀{x}") == (1, 3)

    def test_combining_characters_are_not_normalized(self) -> None:
        decomposed = "e\u0301"
        assert balanced("e", "\u0301", decomposed) == m(0, 1, "", "", "")
        assert balanced("\u00e9", "!", decomposed + "!") is None

    def test_combining_mark_inside_body(self) -> None:
        assert balanced("[", "]", "[e\u0301]").body == "e\u0301"  # type: ignore[union-attr]


class TestRegexDelimiters:
    def test_mixed_literal_and_regex(self) -> None:
        assert match_range(re.compile(r"<\w+>"), "</>", "x<a>y<bb>z</></>") == (1, 13)

    def test_regex_matches_variable_width_delimiters(self) -> None:
        text = "x BEGIN a begin b END c end"
        begin = re.compile(r"\bbegin\b", re.IGNORECASE)
        end = re.compile(r"\bend\b", re.IGNORECASE)
        result = balanced(begin, end, text)
        assert result == m(2, 24, "x ", " a begin b END c ", "")

    def test_delimiter_text_is_recoverable(self) -> None:
        text = "pre<<<body>>post"
        result = balanced(re.compile("<+"), re.compile(">+"), text)
        assert result is not None
        assert text[result.start : result.end - len(result.body)] == "<<<"
        assert text[result.end : len(text) - len(result.post)] == ">>"

    def test_identical_regex_delimiters_toggle(self) -> None:
        bar = re.compile(r"\|")
        assert match_range(bar, bar, "a|b|c|d|") == (1, 3)

    def test_equal_length_regex_tie_opens_when_nothing_pending(self) -> None:
        assert match_range(re.compile("[ab]"), re.compile("[bc]"), "b x b") == (0, 4)

    def test_multiline_flag(self) -> None:
        opening = re.compile(r"^\{", re.MULTILINE)
        assert match_range(opening, "}", "a{\n{\nb}") == (3, 6)

    def test_caret_does_not_match_at_search_position(self) -> None:
        assert balanced(re.compile(r"^\{"), "}", "x{a}") is None

    @pytest.mark.parametrize(
        "pattern",
        ["", "x*", r"\b", "(?=a)", "a*?", "|a", r"$", r"^"],
    )
    def test_zero_width_matches_never_count_and_always_terminate(
        self, pattern: str
    ) -> None:
        regex = re.compile(pattern)
        for text in ["", "a", "ab}", "{a}", "aaa}}", "x{x}x"]:
            result = match_range(regex, "}", text)
            if result is not None:
                start, end = result
                found = regex.search(text, start)
                assert found is not None
                assert found.end() > start
                assert found.end() <= end

    def test_zero_width_alternative_skips_to_the_next_position(self) -> None:
        # "|a" prefers the empty match, so it never matches at an "a"'s own index
        # but nothing loops forever.
        assert balanced(re.compile("|a"), "}", "aa}") is None

    def test_regex_with_empty_and_nonempty_matches(self) -> None:
        assert match_range(re.compile("a*"), "}", "xaa}") == (1, 3)

    def test_zero_width_closing(self) -> None:
        assert balanced("{", re.compile("(?=})"), "{a}") is None


class TestErrors:
    @pytest.mark.parametrize("bad", [None, 1, b"{", ["{"], object()])
    def test_unsupported_delimiter_type(self, bad: object) -> None:
        with pytest.raises(TypeError, match=r"delimiter must be str or re\.Pattern"):
            balanced(bad, "}", "{}")  # type: ignore[arg-type]
        with pytest.raises(TypeError, match=r"delimiter must be str or re\.Pattern"):
            match_range("{", bad, "{}")  # type: ignore[arg-type]

    @pytest.mark.parametrize("bad", [None, 1, b"{}", ["{}"]])
    def test_unsupported_text_type(self, bad: object) -> None:
        with pytest.raises(TypeError, match="text must be str"):
            balanced("{", "}", bad)  # type: ignore[arg-type]

    def test_bytes_pattern(self) -> None:
        with pytest.raises(TypeError, match="compiled from str"):
            balanced(re.compile(b"{"), "}", "{}")  # type: ignore[arg-type]

    def test_empty_literal_delimiter(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            balanced("", "}", "{}")
        with pytest.raises(ValueError, match="must not be empty"):
            match_range("{", "", "{}")

    def test_validation_does_not_depend_on_text(self) -> None:
        with pytest.raises(ValueError, match="must not be empty"):
            balanced("{", "", "")


class TestScale:
    def test_deep_nesting_does_not_recurse(self) -> None:
        depth = max(sys.getrecursionlimit(), 1000) * 100
        text = "{" * depth + "}" * depth
        assert match_range("{", "}", text) == (0, 2 * depth - 1)

    def test_deep_unclosed_nesting(self) -> None:
        depth = 100_000
        text = "(" * depth + ")" * (depth - 1)
        assert match_range("(", ")", text) == (1, 2 * depth - 2)

    def test_large_input_without_match(self) -> None:
        assert balanced("{", "}", "x" * 10_000_000) is None

    def test_large_input_with_match_at_the_end(self) -> None:
        text = "x" * 5_000_000 + "{y}"
        result = balanced("{", "}", text)
        assert result is not None
        assert result.body == "y"
        assert result.start == 5_000_000

    def test_many_adjacent_pairs(self) -> None:
        assert match_range("{", "}", "{" + "{}" * 100_000) == (1, 2)

    def test_many_unmatched_closers(self) -> None:
        assert match_range("{", "}", "}" * 100_000 + "{}") == (100_000, 100_001)
