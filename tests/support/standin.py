"""The command that runs a module of the tests as a stand-in for a program the daemon starts (Mercury,
Direwolf): the base interpreter itself, with this checkout and the environment's packages on its path.

A venv's python.exe on Windows is a launcher that runs the base interpreter as its child, so the
process the daemon started would not be the one that holds the ports, as it is for the real programs.
"""

import site
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PYTHON = getattr(sys, "_base_executable", "") or sys.executable


def python_command(code: str) -> list[str]:
    """Run `code` in the base interpreter with the checkout and this environment's site folders on its path, and
    none of the base interpreter's own (`-S`), as the venv's python has."""
    return [
        PYTHON,
        "-S",
        "-c",
        f"import site, sys; sys.path.insert(0, {str(ROOT)!r}); "
        f"[site.addsitedir(f) for f in {site.getsitepackages()!r}]; {code}",
    ]


def module_command(module: str) -> list[str]:
    """Run the module of the tests as the program."""
    return python_command(f"import runpy; runpy.run_module({module!r}, run_name='__main__')")
