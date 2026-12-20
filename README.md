<p align="center">
  <img src="https://raw.githubusercontent.com/sashsinha/balanced-match/main/.github/assets/logo.svg" alt="balanced-match logo" width="128" height="128">
</p>

<h1 align="center">balanced-match</h1>

<p align="center">
  Find the first balanced pair of delimiters, like <code>{</code> and <code>}</code> or <code>&lt;b&gt;</code> and <code>&lt;/b&gt;</code>, in a Python string.
</p>

<p align="center">
  <a href="https://pypi.org/project/balanced-match/"><img src="https://img.shields.io/pypi/v/balanced-match?color=4338CA" alt="PyPI version"></a>
  <a href="https://pypi.org/project/balanced-match/"><img src="https://img.shields.io/pypi/pyversions/balanced-match" alt="Supported Python versions"></a>
  <a href="https://pepy.tech/projects/balanced-match"><img src="https://static.pepy.tech/badge/balanced-match/month" alt="Monthly downloads"></a>
  <a href="https://pypi.org/project/balanced-match/"><img src="https://img.shields.io/pypi/status/balanced-match" alt="Development status"></a>
  <a href="https://github.com/sashsinha/balanced-match/actions/workflows/ci.yml"><img src="https://github.com/sashsinha/balanced-match/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <br>
  <img src="https://img.shields.io/badge/coverage-100%25-brightgreen" alt="Branch coverage 100%">
  <a href="https://mypy-lang.org/"><img src="https://img.shields.io/badge/typed-mypy%20strict-2A6DB2" alt="Typed with strict mypy"></a>
  <img src="https://img.shields.io/badge/dependencies-0-brightgreen" alt="Zero runtime dependencies">
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://github.com/astral-sh/uv"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json" alt="uv"></a>
  <a href="https://github.com/sashsinha/balanced-match/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/balanced-match?color=9333EA" alt="MIT License"></a>
</p>

```python
>>> from balanced_match import balanced
>>> balanced("{", "}", "before{outer{inner}}after")
Match(start=6, end=19, pre='before', body='outer{inner}', post='after')
```

`balanced-match` is a small, pure-Python, fully typed library with no
runtime dependencies. It is a Python implementation of the JavaScript
package [balanced-match](https://github.com/juliangruber/balanced-match),
with Python-native indices and a precisely specified behavior for
malformed input, overlapping delimiters, and regular expressions.

It is not an HTML, JSON, or programming-language parser: it does not know
about quotes, escapes, comments, or grammar. It finds delimiters.

## Installation

```console
uv add balanced-match
```

or

```console
pip install balanced-match
```

Requires Python 3.11 or newer.

## API

```python
from balanced_match import Match, balanced, match, match_range
```

### `balanced(opening, closing, text, /) -> Match | None`

Returns the first balanced pair of `opening` and `closing` in `text`, or
`None` if no opening delimiter is ever closed.

`opening` and `closing` are each a non-empty `str` or a compiled
`re.Pattern[str]`. They may be mixed.

### `match(opening, closing, text, /) -> Match | None`

An alias of `balanced`.

### `match_range(opening, closing, text, /) -> tuple[int, int] | None`

Returns only `(start, end)`, without building the `pre`, `body`, and `post`
substrings. It runs the same engine as `balanced`, so the two always agree.

### `Match`

An immutable, slotted dataclass:

| Field   | Type  | Meaning                                                    |
| ------- | ----- | ---------------------------------------------------------- |
| `start` | `int` | Index where the opening delimiter begins.                  |
| `end`   | `int` | Index where the closing delimiter **begins**.              |
| `pre`   | `str` | Text before the opening delimiter.                         |
| `body`  | `str` | Text between the delimiters.                               |
| `post`  | `str` | Text after the closing delimiter.                          |

Indices are ordinary Python `str` indices (Unicode code points).

> [!IMPORTANT]
> `end` is the index of the first character of the closing delimiter, not an
> exclusive slice endpoint. `text[start]` and `text[end]` are the first
> characters of the two delimiters. To slice the whole match including both
> delimiters, use `text[m.start : len(text) - len(m.post)]`.

For any match, `pre + opening + body + closing + post == text`, where
`opening` and `closing` are the delimiter text actually matched.

### Errors

| Situation                                           | Exception    |
| --------------------------------------------------- | ------------ |
| `text` is not a `str`                               | `TypeError`  |
| A delimiter is not a `str` or `re.Pattern`          | `TypeError`  |
| A delimiter is a `bytes` pattern                    | `TypeError`  |
| A literal delimiter is the empty string             | `ValueError` |

## Examples

### Nested braces

```python
>>> balanced("{", "}", "pre{in{nested}}post")
Match(start=3, end=14, pre='pre', body='in{nested}', post='post')
>>> balanced("{", "}", "pre{first}between{second}post")
Match(start=3, end=9, pre='pre', body='first', post='between{second}post')
```

### Content between tags

```python
>>> balanced("<p>", "</p>", "<div><p>Hello <p>nested</p></p></div>").body
'Hello <p>nested</p>'
```

### Indices only

```python
>>> from balanced_match import match_range
>>> match_range("{", "}", "a{b}c")
(1, 3)
```

### Identical delimiters

When `opening == closing`, occurrences pair up left to right and never nest:

```python
>>> balanced('"', '"', 'say "hi" and "bye"')
Match(start=4, end=7, pre='say ', body='hi', post=' and "bye"')
```

### Unicode

```python
>>> balanced("«", "»", "a«b«c»d»e")
Match(start=1, end=7, pre='a', body='b«c»d', post='e')
>>> match_range("{", "}", "😀{x}")  # JavaScript would report (2, 4)
(1, 3)
```

### Regular expressions

```python
>>> import re
>>> balanced(re.compile(r"\s+\{\s+"), re.compile(r"\s+\}\s+"), "pre  {   in{nest}   }  post")
Match(start=3, end=17, pre='pre', body='in{nest}', post='post')
>>> begin = re.compile(r"\bbegin\b", re.IGNORECASE)
>>> end = re.compile(r"\bend\b", re.IGNORECASE)
>>> balanced(begin, end, "BEGIN a begin b END c end").body
' a begin b END c '
```

A regex delimiter can match different text each time. Recover the text that
was actually matched from the result:

```python
>>> text = "pre<<<body>>post"
>>> m = balanced(re.compile("<+"), re.compile(">+"), text)
>>> text[m.start : m.end - len(m.body)], text[m.end : len(text) - len(m.post)]
('<<<', '>>')
```

### Handling `None`

Both functions return `None` when there is no balanced pair, so check before
using the result:

```python
>>> if (m := balanced("{", "}", "no braces here")) is None:
...     print("no match")
... else:
...     print(m.body)
no match
```

## Matching rules

`text` is read from left to right as a sequence of **non-overlapping**
delimiter occurrences:

1. Each opening delimiter is pushed onto a stack. A closing delimiter closes
   the most recent unclosed opening delimiter.
2. As soon as the **first** opening delimiter is closed, that pair is
   returned. Everything after it is ignored.
3. A closing delimiter with nothing open is skipped.
4. If the first opening delimiter is never closed, the closed pair whose
   opening delimiter is leftmost is returned. If nothing was closed, the
   result is `None`.
5. If both delimiters occur at the same index, the longer occurrence wins.
   If they are equally long, it closes when something is open and opens
   otherwise. This is how identical delimiters pair up.
6. After a delimiter occurrence, reading resumes immediately after it, so
   one occurrence never shares characters with another.

### Malformed input

```python
>>> balanced("{", "}", "{{a}")       # extra opening delimiter
Match(start=1, end=3, pre='{', body='a', post='')
>>> balanced("{", "}", "{a}}")       # extra closing delimiter
Match(start=0, end=2, pre='', body='a', post='}')
>>> balanced("{", "}", "pre}{in{nest}}post")
Match(start=4, end=13, pre='pre}', body='in{nest}', post='post')
>>> balanced("{", "}", "pre{body{in}post")
Match(start=8, end=11, pre='pre{body', body='in', post='post')
>>> balanced("{", "}", "{nope") is None
True
```

### Overlapping and prefix-sharing delimiters

```python
>>> balanced("{{", "}}", "pre{{{in}}}post")   # "{{" at 3, then "{" is plain text
Match(start=3, end=8, pre='pre', body='{in', post='}post')
>>> balanced("<?", "?>", "pre<?>post") is None   # "<?" and "?>" cannot share "?"
True
>>> balanced("<", "</", "<a</a")    # at index 2, "</" is longer than "<"
Match(start=0, end=2, pre='', body='a', post='a')
```

### Regular-expression delimiters

- Every occurrence of a regex delimiter is found with
  [`Pattern.search`](https://docs.python.org/3/library/re.html#re.Pattern.search),
  starting from the current position of the scan. The string is never
  sliced, so lookbehind, `\b`, and `^`/`$` see the surrounding text.
- **Zero-length matches are never delimiters.** If a pattern matches the
  empty string at an index, the search continues from the next index. A
  pattern such as `x*?` or `|x` that prefers the empty match at an index
  therefore never matches there.
- Pattern flags (`re.IGNORECASE`, `re.MULTILINE`, …) apply as compiled.
- Length comparisons in rule 5 use the length of the match the regex engine
  returned at that index, which is not necessarily the longest possible one.

## Complexity

Let *n* be `len(text)`.

- **Literal delimiters:** O(*n* · (|opening| + |closing|)) time in the worst
  case, which is linear for fixed delimiters. Each part of `text` is searched
  a bounded number of times by `str.find`. Well-formed input stops at the
  first complete pair.
- **Regex delimiters:** at most O(*n*) searches, but each search costs
  whatever the pattern costs. Python regexes can backtrack, so no linear-time
  guarantee is made for arbitrary patterns.
- **Space:** O(*d*) auxiliary, where *d* is the maximum nesting depth, plus
  the returned substrings for `balanced`. The algorithm is iterative, so deep
  nesting can never raise `RecursionError`.

Measured numbers are in [`benchmarks/`](https://github.com/sashsinha/balanced-match/blob/main/benchmarks/README.md).

## Relationship to the JavaScript balanced-match

This project is an independent, original Python implementation inspired by
[juliangruber/balanced-match](https://github.com/juliangruber/balanced-match).
The behavior was specified against upstream version **5.0.2** (commit
[`b3ca96d`](https://github.com/juliangruber/balanced-match/commit/b3ca96de4ab538c94a086c37daa1bfeab3d5d450)),
whose tests and README examples are included in this project's test suite.
For literal delimiters that cannot overlap themselves or each other, results
are identical to upstream; an opt-in differential test checks this against
the real npm package.

Deliberate differences:

| Topic | JavaScript 5.0.2 | Python |
| --- | --- | --- |
| Indices | UTF-16 code units | Unicode code points |
| No match | `undefined` | `None` |
| `range()` | `range(a, b, str)` | `match_range(...)`, so the built-in `range` is not shadowed |
| Overlapping occurrences | Delimiters may overlap each other, e.g. `balanced('<?', '?>', 'pre<?>post')` matches with the shared `?` | Occurrences never overlap; that example returns `None` |
| Same index | The opening delimiter always wins | The longer occurrence wins (rule 5) |
| Regex delimiters | The text of the **first** regex match is used as a literal for every other occurrence | The regex is matched at every occurrence |
| Zero-length regex matches | Not specified | Never a delimiter |
| Invalid arguments | Usually `undefined` | `TypeError` or `ValueError` |
| Result | Plain object | Frozen, slotted `Match` dataclass |

These choices guarantee that `pre`, the delimiters, `body`, and `post`
always reconstruct the input exactly.

## Limitations

- Not a parser: no awareness of quotes, escapes, comments, or CDATA. A brace
  inside a string literal is still a brace.
- Only the first balanced pair is returned. To find later pairs, search
  again in `m.post` (and add the consumed length to its indices).
- Matching is by code point. No Unicode normalization or grapheme
  segmentation is applied: a precomposed `é` does not match `e` followed by a
  combining accent.
- Regex delimiters have no linear-time guarantee and cannot match the empty
  string.
- `bytes` input is not supported.

## Development

```console
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy --strict src
uv run pytest --cov
uv build
uv run python benchmarks/bench.py
```

The upstream differential test runs only when `BALANCED_MATCH_UPSTREAM` points
to an installed `balanced-match@5.0.2` npm package; Node.js is never needed
otherwise. See [`tests/test_upstream_differential.py`](https://github.com/sashsinha/balanced-match/blob/main/tests/test_upstream_differential.py).

## License

[MIT](https://github.com/sashsinha/balanced-match/blob/main/LICENSE). Includes the MIT notice of the original JavaScript
balanced-match, from which documented behavior and test vectors were adapted.
