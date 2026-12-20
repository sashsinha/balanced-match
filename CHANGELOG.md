# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.0.0] - 2026-12-20

### Added

- `balanced()` and its alias `match()`, returning a frozen, slotted `Match`
  with `start`, `end`, `pre`, `body`, and `post`.
- `match_range()`, returning `(start, end)` without building substrings.
- Literal `str` and compiled `re.Pattern[str]` delimiters, freely mixed.
- Documented matching rules for nesting, malformed input, identical
  delimiters, overlapping and prefix-sharing delimiters, and zero-length
  regex matches.
- Behavior compatible with JavaScript balanced-match 5.0.2 for literal
  delimiters that cannot overlap, with documented deliberate differences.
- PEP 561 type information (`py.typed`).

[Unreleased]: https://github.com/sashsinha/balanced-match/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/sashsinha/balanced-match/releases/tag/v1.0.0
