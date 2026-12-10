import importlib.metadata

import claudechestra_setup


def test_version_matches_package_metadata() -> None:
    assert claudechestra_setup.__version__ == importlib.metadata.version("claudechestra-setup")
    assert claudechestra_setup.__version__
