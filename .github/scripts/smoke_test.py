"""Smoke-test an installed balanced-match wheel from outside the repository."""

import importlib.metadata
import re
import sys
from pathlib import Path

import balanced_match as bm

location = Path(bm.__file__).resolve()
assert Path(sys.prefix).resolve() in location.parents, location
assert (location.parent / "py.typed").is_file()
assert importlib.metadata.version("balanced-match") == sys.argv[1]
assert importlib.metadata.requires("balanced-match") is None
assert sorted(bm.__all__) == ["Match", "balanced", "match", "match_range"]

result = bm.balanced("{", "}", "before{outer{inner}}after")
assert result == bm.Match(6, 19, "before", "outer{inner}", "after"), result
assert bm.match is bm.balanced
assert bm.match_range("{", "}", "a{b}c") == (1, 3)
assert bm.match_range(re.compile("<+"), ">", "x<<y>") == (1, 4)
assert bm.balanced("{", "}", "nope") is None

print(f"smoke test passed: {location}")
