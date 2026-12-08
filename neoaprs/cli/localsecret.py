"""The page's local secret: what makes a program or window on this computer the operator's.

The daemon makes it once, in an owner-only file of the data folder. A program reads it and sends
`Authorization: Bearer <secret>`. `open_url` never sends it: it asks for a one-time address that opens the
page with a proof bound to the port it asks (`proof`), so whatever answers there learns nothing to use."""

import hashlib
import hmac
import http.client
import json
import logging
import os
import re
import secrets
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit
from pathlib import Path

log = logging.getLogger("neoaprs.cli")

SECRET_FILE = "neoaprs-web.secret"  # noqa: S105  (the name of a file, not a secret)
SECRET_FORM = re.compile(r"[0-9a-f]{64}")
# POST here with the proof (or the Bearer) gives `{"path": "/open/<ticket>"}`; that address works once, for a minute.
TICKET_PATH = "open"
PROOF = "NeoAPRS-Proof "
TICKET_FORM = re.compile(r"/open/[A-Za-z0-9_-]{16,64}")
ASK_SEC = 2.0
# The page is local, so an environment proxy must not be used.
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def write_private(path: Path, data: bytes) -> None:
    """Write the file atomically, with the owner-only mode set before any byte is written."""
    tmp = path.with_name(path.name + ".new")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_secret(data_dir: Path) -> str | None:
    """Return the secret of the data folder's daemon, or None while there is none."""
    try:
        text = (data_dir / SECRET_FILE).read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        return None
    return text if SECRET_FORM.fullmatch(text) else None


def ensure_secret(data_dir: Path) -> str:
    """Return the secret, made and written first if the folder has none; raise OSError if it cannot be written."""
    found = read_secret(data_dir)
    if found is not None:
        try:
            (data_dir / SECRET_FILE).chmod(0o600)
        except OSError:
            pass  # a system without such modes
        return found
    made = secrets.token_hex(32)
    write_private(data_dir / SECRET_FILE, (made + "\n").encode("ascii"))
    return made


def bearer(secret: str) -> dict[str, str]:
    """The header a program sends with each request, the WebSocket's upgrade included."""
    return {"Authorization": f"Bearer {secret}"}


def proof_mac(secret: str, body: str) -> str:
    return hmac.new(secret.encode(), b"neoaprs-ticket " + body.encode(), hashlib.sha256).hexdigest()


def proof(secret: str, port: int, now: float | None = None) -> str:
    """`port.time.random.mac`: good once, within a minute, only for the daemon on `port`."""
    body = f"{port}.{int(time.time() if now is None else now)}.{secrets.token_hex(16)}"
    return f"{body}.{proof_mac(secret, body)}"


def open_url(data_dir: Path, page: str) -> str:
    """Return the address that opens the page at `page` as this computer's, once.

    Without the secret or an answer it is `page` itself, which then asks to be opened from NeoAPRS."""
    secret = read_secret(data_dir)
    if secret is None:
        log.info("the page's secret is not in %s: the page opens without it", data_dir)
        return page
    try:
        port = urlsplit(page).port
    except ValueError:
        port = None
    if port is None:
        return page
    asked = {"Authorization": PROOF + proof(secret, port)}
    # the loopback address the daemon wrote into its data folder
    request = urllib.request.Request(page + TICKET_PATH, data=b"", method="POST", headers=asked)  # noqa: S310
    try:
        with _DIRECT.open(request, timeout=ASK_SEC) as answer:
            path = json.loads(answer.read(1024)).get("path", "")
    except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError, AttributeError) as e:
        log.info("the page gave no address to open it with (%s): it opens without one", e)
        return page
    if not isinstance(path, str) or not TICKET_FORM.fullmatch(path):
        return page
    return page.rstrip("/") + path
