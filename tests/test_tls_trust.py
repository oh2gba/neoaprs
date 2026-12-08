"""Every outbound TLS client of the daemon takes its trust from neoaprs/httpstrust.py (the system's roots plus
certifi's): a context made anywhere else would fail on a fresh Windows that lacks a root."""

import re
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "neoaprs"
# an opener that only ever reaches this computer over plain http
LOOPBACK_OPENERS = {"cli/daemonstate.py", "cli/localsecret.py"}


def sources() -> dict[str, str]:
    return {
        path.relative_to(PACKAGE).as_posix(): path.read_text(encoding="utf-8") for path in sorted(PACKAGE.rglob("*.py"))
    }


def test_no_tls_context_is_made_outside_httpstrust_but_the_page_servers_own() -> None:
    made = {name for name, text in sources().items() if "create_default_context(" in text}
    assert made == {"httpstrust.py"}
    servers = {name: re.findall(r"ssl\.SSLContext\(([^)]*)\)", text) for name, text in sources().items()}
    assert {name: found for name, found in servers.items() if found} == {
        "web/secureside.py": ["ssl.PROTOCOL_TLS_SERVER"]
    }


def test_every_url_opener_has_the_https_handler_of_httpstrust() -> None:
    for name, text in sources().items():
        assert "urlopen(" not in text, name
        if name in LOOPBACK_OPENERS:
            continue
        for first in re.findall(r"build_opener\(\s*(\w+)", text):
            assert first == "https_handler", name
