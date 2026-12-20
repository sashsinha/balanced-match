# Benchmarks

`bench.py` uses only the standard library (`timeit`). Each number is the
best of five repeats divided by the number of calls per repeat.

```console
uv run python benchmarks/bench.py                 # n = 10k, 100k, 1M
uv run python benchmarks/bench.py 1000 50000      # custom sizes
```

| Case | Input of length *n* |
| --- | --- |
| no match | `"x" * n` |
| match at end | `"x" * (n - 3) + "{y}"` |
| deeply nested | `"{" * (n/2) + "}" * (n/2)` |
| many adjacent pairs, unclosed | `"{" + "{}" * (n/2)` — the outer `{` never closes, so the whole string is scanned |
| malformed, unclosed outer | `"{" * (n/2) + "}" * (n/2 - 1)` |
| closers only, no opener | `"}" * n` |
| multi-character, nested | `"<b>" * (n/7) + "</b>" * (n/7)` |
| regex delimiters, nested | `"begin " * (n/10) + "end " * (n/10)` with `\bbegin\b` / `\bend\b` |
| regex delimiters, no match | `"x" * n` with the same patterns |

## Results

Measured on 2026-12-20, Apple M3 Pro, macOS 26.6, CPython from
`uv python install`. Times are per call. Numbers on other machines will
differ; compare rows and columns, not absolute values.

### Python 3.15.3

```text
Python 3.15.3 (CPython)
macOS-26.6-arm64-arm-64bit-Mach-O, arm64

balanced, short string                 1.50 us
match_range, short string              1.09 us

case                                    n=10,000       n=100,000     n=1,000,000
no match                                0.001 ms        0.002 ms        0.018 ms
match at end                            0.002 ms        0.006 ms        0.049 ms
deeply nested                           1.313 ms       13.305 ms      138.181 ms
many adjacent pairs, unclosed           1.177 ms       11.825 ms      117.959 ms
malformed, unclosed outer               1.307 ms       13.148 ms      143.659 ms
closers only, no opener                 0.001 ms        0.002 ms        0.018 ms
multi-character, nested                 0.385 ms        3.984 ms       40.971 ms
regex delimiters, nested                0.521 ms        5.510 ms       56.153 ms
regex delimiters, no match              0.058 ms        0.581 ms        5.824 ms
```

### Python 3.11.10

```text
Python 3.11.10 (CPython)
macOS-26.6-arm64-arm-64bit, arm64

balanced, short string                 1.66 us
match_range, short string              1.18 us

case                                    n=10,000       n=100,000     n=1,000,000
no match                                0.001 ms        0.002 ms        0.018 ms
match at end                            0.002 ms        0.006 ms        0.050 ms
deeply nested                           1.488 ms       14.798 ms      155.747 ms
many adjacent pairs, unclosed           1.446 ms       14.857 ms      146.155 ms
malformed, unclosed outer               1.484 ms       14.983 ms      154.289 ms
closers only, no opener                 0.001 ms        0.002 ms        0.017 ms
multi-character, nested                 0.432 ms        4.481 ms       45.831 ms
regex delimiters, nested                0.527 ms        5.208 ms       53.157 ms
regex delimiters, no match              0.064 ms        0.663 ms        6.206 ms
```

## Reading the results

- Every case grows linearly with *n*: each 10× larger input takes about 10×
  longer.
- Inputs that contain no opening delimiter, or whose first pair closes
  early, cost one or two `str.find` calls in C and are effectively free.
- When many delimiters must be visited (deep nesting, malformed input whose
  outer delimiter never closes), the cost is roughly 120–160 ns per
  delimiter occurrence: one iteration of a Python loop.
- No native extension is planned for 1.x; the pure-Python loop already scans
  a million delimiters in well under a second.
