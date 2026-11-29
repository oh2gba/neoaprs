"""The tests of tests/realrig start the shipped rigctld (`.venv/tools/hamlib`, made by scripts/build-hamlib) on
Hamlib's Dummy: skipped where it was not built. Each is marked `realrig` (tests/support/markers.py)."""

from pathlib import Path

import pytest

from neoaprs import bundled, childprogram

HERE = Path(__file__).parent
RIGCTLD = bundled.tools_dir() / "hamlib" / childprogram.program_file("rigctld")


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    if RIGCTLD.is_file():
        return
    skip = pytest.mark.skip(reason=f"no shipped rigctld at {RIGCTLD} (scripts/build-hamlib --install)")
    for item in items:
        if HERE in item.path.parents:
            item.add_marker(skip)
