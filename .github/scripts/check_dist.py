"""Validate the wheel and sdist in a dist directory.

Usage: python .github/scripts/check_dist.py [dist]
"""

import sys
import tarfile
import tomllib
import zipfile
from email.message import Message
from email.parser import Parser
from pathlib import Path

PACKAGE_FILES = {"__init__.py", "_core.py", "py.typed"}
SDIST_FILES = {
    "CHANGELOG.md",
    "LICENSE",
    "PKG-INFO",
    "README.md",
    "pyproject.toml",
    "pyproject.toml.orig",
    *(f"src/balanced_match/{name}" for name in PACKAGE_FILES),
    *(f"tests/{path.name}" for path in Path("tests").glob("*.py")),
}


def check(condition: bool, message: str) -> None:  # noqa: FBT001
    if not condition:
        raise SystemExit(f"check_dist: {message}")


def check_metadata(metadata: Message, version: str) -> None:
    check(metadata["Name"] == "balanced-match", "wrong Name")
    check(metadata["Version"] == version, "wrong Version")
    check(metadata["License-Expression"] == "MIT", "missing License-Expression")
    check(metadata.get_all("License-File") == ["LICENSE"], "missing License-File")
    check(metadata["Requires-Python"] == ">=3.11", "wrong Requires-Python")
    check(not metadata.get_all("Requires-Dist"), "runtime dependencies declared")
    check("Typing :: Typed" in metadata.get_all("Classifier", []), "not Typed")


def main(dist: Path) -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text("utf-8"))
    version = pyproject["project"]["version"]
    stem = f"balanced_match-{version}"

    wheel = dist / f"{stem}-py3-none-any.whl"
    sdist = dist / f"{stem}.tar.gz"
    check(wheel.is_file(), f"{wheel} not found")
    check(sdist.is_file(), f"{sdist} not found")

    with zipfile.ZipFile(wheel) as archive:
        names = {name for name in archive.namelist() if not name.endswith("/")}
        info = f"{stem}.dist-info"
        expected = {f"balanced_match/{name}" for name in PACKAGE_FILES} | {
            f"{info}/{name}"
            for name in ("METADATA", "RECORD", "WHEEL", "licenses/LICENSE")
        }
        check(names == expected, f"unexpected wheel contents: {sorted(names)}")
        text = archive.read(f"{info}/METADATA").decode()
        check_metadata(Parser().parsestr(text), version)
        check(
            "Tag: py3-none-any" in archive.read(f"{info}/WHEEL").decode(),
            "wheel is not py3-none-any",
        )

    with tarfile.open(sdist) as archive:
        members = {
            name.removeprefix(f"{stem}/")
            for name in archive.getnames()
            if not archive.getmember(name).isdir()
        }
        check(members == SDIST_FILES, f"unexpected sdist contents: {sorted(members)}")
        handle = archive.extractfile(f"{stem}/PKG-INFO")
        check(handle is not None, "unreadable PKG-INFO")
        assert handle is not None
        check_metadata(Parser().parsestr(handle.read().decode()), version)

    print(f"check_dist: {wheel.name} and {sdist.name} are valid")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "dist"))
