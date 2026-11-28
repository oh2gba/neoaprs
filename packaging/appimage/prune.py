#!/usr/bin/env python3
"""Remove from a CPython prefix what NeoAPRS does not run: CPython's tests, Tk, documentation and
type stubs.

  prune.py USR                    scripts/build-appimage, with the image's own Python
  prune.py --python-only PREFIX   scripts/build-deb: the same Python in /opt/neoaprs
  prune.py --macos RESOURCES      scripts/build-macos-app: Contents/Resources

On Linux the shared libpython and `_dbm` go too; the macOS launcher needs libpython."""

import shutil
import sys
from pathlib import Path

STDLIB_DROP = ("test", "idlelib", "tkinter", "turtledemo", "ensurepip", "pydoc_data", "site-packages/pip")


def remove(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def prune_python(usr: Path, macos: bool = False) -> None:
    lib = usr / "lib" / "python3.13"
    for name in STDLIB_DROP:
        remove(lib / name)
    for path in list(lib.glob("lib-dynload/_tkinter*")) + list(lib.glob("config-3.13-*")):
        remove(path)
    patterns = [
        "lib/tcl*",
        "lib/tk*",
        "lib/itcl*",
        "lib/thread*",
        "lib/libtcl*",
        "lib/pkgconfig",
        "include",
        "share",
        "bin/python*-config",
        "lib/python3.13/site-packages/pip-*",
    ]
    if not macos:
        patterns += ["lib/libpython3*", "lib/python3.13/lib-dynload/_dbm*"]
    for pattern in patterns:
        for path in usr.glob(pattern):
            remove(path)
    site = lib / "site-packages"
    for path in list(lib.rglob("__pycache__")) + [
        p for p in site.rglob("*") if p.is_dir() and p.name in ("test", "tests")
    ]:
        remove(path)
    for path in list(site.rglob("*.pyi")):
        remove(path)
    # PyObjC's tests and debug symbols (14 MB), brought by bleak on macOS.
    for path in [site / "PyObjCTest", *site.rglob("*.dSYM")]:
        remove(path)


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 2
    mode = sys.argv[1] if len(sys.argv) > 2 else ""
    usr = Path(sys.argv[-1]).resolve()
    prune_python(usr, macos=mode == "--macos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
