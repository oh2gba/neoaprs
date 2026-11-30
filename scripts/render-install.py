#!/usr/bin/env python3
"""Render packaging/install.sh.in into the release's install.sh.

  scripts/render-install.py VERSION WHEEL REQUIREMENTS > install.sh

WHEEL is the release's wheel file (its name makes the address, its SHA-256 is checked by the
script); REQUIREMENTS is `uv export --frozen --no-dev --no-emit-project` of the release's lock."""

import argparse
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "packaging" / "install.sh.in"
RELEASES = "https://github.com/oh2gba/neoaprs/releases/download"


def render(version: str, wheel: Path, requirements: str, template: str | None = None) -> str:
    """Return the script; a requirement without a hash or a placeholder left raises ValueError."""
    blocks: list[str] = []
    for line in requirements.splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            if line[0].isspace() and blocks:
                blocks[-1] += line
            else:
                blocks.append(line)
    if not blocks or "REQUIREMENTS" in requirements:
        raise ValueError("the requirements are empty or hold the script's end marker")
    unhashed = [block.split()[0] for block in blocks if "--hash=sha256:" not in block]
    if unhashed:
        raise ValueError(f"requirements without hashes (uv export without --no-hashes): {unhashed}")
    text = (template if template is not None else TEMPLATE.read_text(encoding="utf-8")).replace(
        "@REQUIREMENTS@", requirements.rstrip("\n")
    )
    text = (
        text.replace("@VERSION@", version)
        .replace("@WHEEL_URL@", f"{RELEASES}/v{version}/{wheel.name}")
        .replace("@WHEEL_SHA256@", hashlib.sha256(wheel.read_bytes()).hexdigest())
    )
    left = re.findall(r"@[A-Z_]+@", text)
    if left:
        raise ValueError(f"placeholders left: {sorted(set(left))}")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the release's install.sh.")
    parser.add_argument("version")
    parser.add_argument("wheel", type=Path)
    parser.add_argument("requirements", type=Path)
    args = parser.parse_args()
    try:
        sys.stdout.write(render(args.version, args.wheel, args.requirements.read_text(encoding="utf-8")))
    except (OSError, ValueError) as e:
        print(f"render-install.py: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
