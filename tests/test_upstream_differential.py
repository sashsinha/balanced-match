"""Differential test against the pinned JavaScript balanced-match 5.0.2.

Opt-in: set ``BALANCED_MATCH_UPSTREAM`` to the directory of an installed
``balanced-match@5.0.2`` npm package and have ``node`` on ``PATH``::

    npm install --prefix /tmp/upstream balanced-match@5.0.2
    BALANCED_MATCH_UPSTREAM=/tmp/upstream/node_modules/balanced-match uv run pytest

Only literal delimiters that cannot overlap themselves or each other are
compared, and text is limited to the Basic Multilingual Plane, where Python
indices and JavaScript UTF-16 offsets coincide. Outside that domain the two
implementations differ by design.
"""

import json
import os
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from balanced_match import match_range

UPSTREAM_VERSION = "5.0.2"
PAIRS = [
    ("{", "}"),
    ("(", ")"),
    ("<b>", "</b>"),
    ("«", "»"),
    ("|", "|"),
    ("ab", "ab"),
    ("BEGIN", "END"),
]
NODE_SCRIPT = """
const { range } = require(process.argv[1]);
const cases = JSON.parse(require("fs").readFileSync(0, "utf8"));
process.stdout.write(JSON.stringify(cases.map(([a, b, s]) => range(a, b, s) ?? null)));
"""


def _upstream_dir() -> Path:
    location = os.environ.get("BALANCED_MATCH_UPSTREAM")
    if not location:
        pytest.skip("BALANCED_MATCH_UPSTREAM is not set")
    if shutil.which("node") is None:
        pytest.skip("node is not installed")
    package = Path(location)
    version = json.loads((package / "package.json").read_text("utf-8"))["version"]
    assert version == UPSTREAM_VERSION, f"expected upstream {UPSTREAM_VERSION}"
    return package


def _cases(count: int, seed: int) -> list[tuple[str, str, str]]:
    rng = random.Random(seed)
    cases = []
    for _ in range(count):
        opening, closing = rng.choice(PAIRS)
        pieces = [opening, closing, opening[0], closing[-1], "x", "é", " ", "\n"]
        text = "".join(rng.choices(pieces, k=rng.randint(0, 25)))
        cases.append((opening, closing, text))
    return cases


def test_agrees_with_upstream_on_compatible_inputs() -> None:
    package = _upstream_dir()
    cases = _cases(count=20_000, seed=20261220)
    completed = subprocess.run(  # noqa: S603
        [shutil.which("node") or "node", "-e", NODE_SCRIPT, str(package.resolve())],
        input=json.dumps(cases),
        capture_output=True,
        check=True,
        text=True,
        encoding="utf-8",
    )
    expected = json.loads(completed.stdout)
    mismatches = [
        (case, theirs, ours)
        for case, theirs in zip(cases, expected, strict=True)
        if (ours := match_range(*case)) != (tuple(theirs) if theirs else None)
    ]
    assert not mismatches, mismatches[:10]
