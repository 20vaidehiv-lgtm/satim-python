"""Runs the tests that the documentation gives as examples."""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def example(file: str, name: str) -> str:
    """The Python block of this file where the function `name` is defined."""
    blocks = re.findall(r"```python\n(.+?)```", (ROOT / file).read_text("utf-8"), re.DOTALL)
    [block] = [block for block in blocks if f"def {name}(" in block]
    return str(block)


exec(example("README.md", "test_payment"))  # noqa: S102
exec(example("docs/django.md", "test_delivery"))  # noqa: S102
