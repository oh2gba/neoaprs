"""scripts/neo-pack reads only what git tracks: a note or a scratch module left in the checkout stays out
of the pack that goes to Claude."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_the_pack_holds_the_tracked_manual_and_modules_and_nothing_untracked(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    (checkout / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts" / "neo-pack", checkout / "scripts" / "neo-pack")
    files = {
        "docs/manual/README.md": "The manual. [Radios](radios.md)",
        "docs/manual/radios.md": "RADIOS PAGE",
        "docs/manual/notes.md": "MY OWN NOTES",
        "docs/RADIOS.md": "RADIO LIST",
        "neoaprs/kept.py": '"""KEPT MODULE."""\n',
        "neoaprs/scratch.py": '"""SCRATCH MODULE."""\n',
    }
    for name, text in files.items():
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(checkout)], check=True)
    tracked = ["docs/manual/README.md", "docs/manual/radios.md", "docs/RADIOS.md", "neoaprs/kept.py"]
    subprocess.run(["git", "-C", str(checkout), "add", "--", *tracked], check=True)
    out = tmp_path / "pack.txt"
    done = subprocess.run(
        [sys.executable, str(checkout / "scripts" / "neo-pack"), str(out)], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    pack = out.read_text(encoding="utf-8")
    assert all(word in pack for word in ("RADIOS PAGE", "RADIO LIST", "KEPT MODULE"))
    assert "MY OWN NOTES" not in pack and "SCRATCH MODULE" not in pack
