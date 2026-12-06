"""The manual's section "Verify your download": it carries the program's two public keys, and its
commands for the signature check really verify a release signed as scripts/release signs it.
"""

import base64
import re
import secrets
import shutil
import subprocess
from pathlib import Path

import pytest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from neoaprs.updateasset import PUBLIC_KEY, SPARE_PUBLIC_KEY, sign
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
INSTALL = (ROOT / "docs" / "manual" / "install.md").read_text(encoding="utf-8")
SPKI_HEADER = bytes.fromhex("302a300506032b6570032100")
VERSION = "0.7.0"


def pem_body(raw_key: str) -> str:
    return base64.b64encode(SPKI_HEADER + base64.b64decode(raw_key)).decode()


def test_the_manual_gives_the_key_in_use_and_the_spare_as_the_program_has_them() -> None:
    assert pem_body(PUBLIC_KEY) in INSTALL
    assert pem_body(SPARE_PUBLIC_KEY) in INSTALL


def commands() -> list[str]:
    section = INSTALL.split("### The list against the project's key", 1)[1].split("\n## ", 1)[0]
    first = re.search(r"```\n(.*?)```", section, re.S)
    assert first is not None
    return [line for line in first.group(1).splitlines() if line.strip()]


def openssl_3() -> str:
    found = shutil.which("openssl")
    if found is None or "OpenSSL 3" not in subprocess.run([found, "version"], capture_output=True, text=True).stdout:
        pytest.skip("needs OpenSSL 3")
    return found


def run_manual_commands(folder: Path, key: Ed25519PrivateKey, sums: bytes, signed_by: Ed25519PrivateKey) -> int:
    """Run the manual's commands with `key` in place of the project's, return the exit code of the last."""
    openssl_3()
    (folder / "SHA256SUMS").write_bytes(sums)
    (folder / "SHA256SUMS.sig").write_text(sign(sums, VERSION, signed_by.private_bytes_raw()), encoding="ascii")
    own = pem_body(base64.b64encode(key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode())
    lines = commands()
    assert lines[0].startswith("printf -- '-----BEGIN PUBLIC KEY-----")
    lines[0] = f"printf -- '-----BEGIN PUBLIC KEY-----\\n{own}\\n-----END PUBLIC KEY-----\\n' > neoaprs-key.pem"
    script = "set -e\n" + "\n".join(line.replace("<version>", VERSION) for line in lines)
    return subprocess.run(["bash", "-c", script], cwd=folder, capture_output=True, text=True).returncode


def test_the_commands_of_the_manual_verify_a_list_signed_with_the_key(tmp_path: Path) -> None:
    key = Ed25519PrivateKey.from_private_bytes(secrets.token_bytes(32))
    assert run_manual_commands(tmp_path, key, b"0" * 64 + b"  NeoAPRS-Setup.exe\n", key) == 0


def test_the_commands_of_the_manual_fail_for_a_list_signed_with_another_key(tmp_path: Path) -> None:
    key, other = (Ed25519PrivateKey.from_private_bytes(secrets.token_bytes(32)) for _ in range(2))
    assert run_manual_commands(tmp_path, key, b"0" * 64 + b"  NeoAPRS-Setup.exe\n", other) != 0


def test_the_release_notes_and_the_download_part_of_the_site_link_to_the_section() -> None:
    link = "https://github.com/oh2gba/neoaprs/blob/master/docs/manual/install.md#verify-your-download"
    assert link in (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert link in (ROOT / "site" / "index.html").read_text(encoding="utf-8")
