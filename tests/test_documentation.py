"""Runs the examples of the documentation."""

import re
from pathlib import Path

ROOT = Path(__file__).parent.parent


def python_blocks(file: str) -> list[str]:
    return re.findall(r"```python\n(.+?)```", (ROOT / file).read_text("utf-8"), re.DOTALL)


def example(file: str, name: str) -> str:
    """The block of this file where the function `name` is defined."""
    [block] = [block for block in python_blocks(file) if f"def {name}(" in block]
    return block


exec(example("README.md", "test_payment"))  # noqa: S102
exec(example("docs/django.md", "test_delivery"))  # noqa: S102


def test_the_fake_server_guide() -> None:
    names: dict[str, object] = {}
    for block in python_blocks("docs/fake-server.md"):
        exec(block, names)  # noqa: S102
