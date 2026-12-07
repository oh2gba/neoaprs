"""A made-up settings file, token and Bitwarden stand-in for the scripts of server/ (server/lib.sh)."""

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TOKEN = "made-up-token-for-this-test"
PASSWORD = "made-up-for-this-test"
USER = "user-made-up"
LOGIN_ENTRY = "made_up_login"
KEY_ENTRY = "made_up_neo_key"
LOGIN = {"protocol": "sftp", "host": "host.invalid", "port": 2222, "user": USER, "password": PASSWORD, "folder": "/"}


def bws_script(entries: dict[str, str]) -> str:
    """A bws that lists ENTRIES for the made-up token and nothing for any other."""
    listed = json.dumps([{"key": key, "value": value} for key, value in entries.items()])
    return (
        "#!/usr/bin/env bash\n"
        f'if [ "$BWS_ACCESS_TOKEN" != {TOKEN} ]; then echo "[]"; exit 0; fi\n'
        f"cat <<'LISTED'\n{listed}\nLISTED\n"
    )


def login_entries(login: dict[str, object] | None = None) -> dict[str, str]:
    return {LOGIN_ENTRY: json.dumps(LOGIN if login is None else login)}


def write_settings(folder: Path, lines: list[str] | None = None) -> Path:
    """A settings file in FOLDER, with a token file beside it; LINES replace the default keys."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "secrets").write_text(f"# made up\n{TOKEN}\n", encoding="utf-8")
    settings = folder / "settings"
    keys = [f"TOKEN_FILE={folder / 'secrets'}", f"LOGIN_ENTRY={LOGIN_ENTRY}"] if lines is None else lines
    settings.write_text("# made up\n" + "\n".join(keys) + "\n", encoding="utf-8")
    return settings


def write_bws(folder: Path, entries: dict[str, str]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    bws = folder / "bws"
    bws.write_text(bws_script(entries), encoding="utf-8")
    bws.chmod(0o755)
    return bws


def copy_script(name: str, server: Path) -> Path:
    """server/NAME and the lib it sources into the folder SERVER."""
    server.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "server" / "lib.sh", server / "lib.sh")
    shutil.copy(ROOT / "server" / name, server / name)
    return server / name
