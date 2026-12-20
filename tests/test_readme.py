import doctest
import re
from pathlib import Path

import balanced_match

README = Path(__file__).parent.parent / "README.md"


def test_readme_examples() -> None:
    blocks = re.findall(r"```python\n(.*?)```", README.read_text("utf-8"), re.DOTALL)
    assert blocks
    parser = doctest.DocTestParser()
    runner = doctest.DocTestRunner(optionflags=doctest.ELLIPSIS)
    globs = {name: getattr(balanced_match, name) for name in balanced_match.__all__}
    globs["re"] = re
    for number, block in enumerate(blocks):
        test = parser.get_doctest(block, globs, f"README block {number}", None, 0)
        runner.run(test)
    assert runner.failures == 0
