from importlib.metadata import version

import satim


def test_installed_version_matches_the_code() -> None:
    assert version("satim-python") == satim.__version__
