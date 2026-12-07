"""The registration the owner may require for Sked and Neo (server/neo/private/registration.php and
api/v1/register.php) under PHP's web server, in a folder laid out as the site is: switched off nothing
changes and no database is made; switched on, a write of an installation the owner has not approved is
refused with `register` and where it stands, and reads go on."""

import hashlib
import json
import secrets
import shutil
import sqlite3
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from neoaprs.updatefetch import multipart
from tests.support.phpserver import PHP, PhpServer
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / "server" / "neo"
RATE_PER_ADDRESS = 10

STUB = """<?php
// Neo's call to Claude, its mail and its worker's kick, stood in for: a line gets the fixed reply.
putenv('NEO_PRIVATE=' . __DIR__ . '/neo-private');
function neo_claude_call(string $key, string $json): ?array { return null; }
function neo_send_mail(string $subject, string $body): bool { return true; }
function neo_kick(): void {}
"""

NOTIFY = """<?php
function status_registration_asked(): array
{
    file_put_contents(__DIR__ . '/../../told', 't', FILE_APPEND);
    return [];
}
"""


def install_id() -> str:
    return secrets.token_hex(16)


def digest(ident: str) -> str:
    return hashlib.sha256(ident.encode()).hexdigest()


class Site(PhpServer):
    def __init__(self, folder: Path) -> None:
        super().__init__(folder / "site")
        self.folder = folder
        self.db = self.site / "private" / "neo.sqlite"
        self.switch = self.site / "private" / "registration.on"

    def start(self, workers: int = 1) -> None:
        (self.site / "api" / "v1").mkdir(parents=True)
        (self.site / "private").mkdir()
        for name in ("chat.php", "skeds.php", "register.php"):
            shutil.copy(SERVER / "api" / "v1" / name, self.site / "api" / "v1" / name)
        shutil.copytree(SERVER / "neo", self.site / "neo")
        for name in ("endpoint.php", "neo.php", "registration.php"):
            shutil.copy(SERVER / "private" / name, self.site / "private" / name)
        (self.site / "neo-private").mkdir()
        (self.site / "neo-private" / "claude.key").write_text("sk-test-key\n")
        (self.site / "neo-private" / "pack.txt").write_text("THE MANUAL\n")
        (self.folder / "stub.php").write_text(
            STUB.replace("__DIR__ . '/neo-private'", repr(str(self.site / "neo-private")))
        )
        self.options += ["-d", f"auto_prepend_file={self.folder / 'stub.php'}"]
        super().start(workers)

    def on(self) -> None:
        self.switch.write_text("on\n")

    def request(self, path: str, body: bytes, kind: str = "application/json") -> tuple[int, dict[str, Any], bytes]:
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/{path}", data=body, headers={"Content-Type": kind}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                raw = response.read()
                return response.status, json.loads(raw), raw
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, json.loads(raw), raw

    def post(self, path: str, body: object) -> tuple[int, dict[str, Any]]:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        code, answer, _ = self.request(path, data)
        return code, answer

    def seen(self, ident: str, seconds_ago: float = 3600) -> str:
        ids = self.site / "private" / "ids"
        ids.mkdir(parents=True, exist_ok=True)
        (ids / digest(ident)).write_text(str(int(time.time() - seconds_ago)))
        return ident

    def chat_say(self, ident: str, call: str = "OH2GBA") -> tuple[int, dict[str, Any]]:
        return self.post("api/v1/chat.php", {"action": "say", "token": ident, "call": call, "text": "QRV"})

    def sked_add(self, ident: str, token: str, call: str = "OH2GBA") -> tuple[int, dict[str, Any]]:
        start = int(time.time()) + 3600
        when = [time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(start + k * 3600)) for k in (0, 1)]
        body = {"action": "add", "token": token, "installation": ident, "call": call, "from": when[0], "to": when[1]}
        return self.post("api/v1/skeds.php", body | {"dial": "7.0541 MHz USB", "note": ""})

    def neo_say(self, ident: str) -> tuple[int, dict[str, Any]]:
        fields = {"id": ident, "version": "0.41.0", "platform": "linux", "lang": "en", "text": "Hello", "logs": ""}
        kind, body = multipart(fields, {})
        code, answer, _ = self.request("neo/say.php", body, kind)
        return code, answer

    def register(self, ident: object, call: object = "OH2GBA", **more: object) -> tuple[int, dict[str, Any]]:
        return self.post("api/v1/register.php", {"installation": ident, "call": call, "version": "0.41.0"} | more)

    def state(self, ident: str) -> tuple[int, dict[str, Any]]:
        return self.post("api/v1/register.php", {"action": "state", "installation": ident})

    def decide(self, ident: str, state: str) -> None:
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE registrations SET state = ?, decided = 1 WHERE installation = ?", (state, digest(ident)))

    def rows(self) -> list[tuple[Any, ...]]:
        with sqlite3.connect(self.db) as db:
            return db.execute(
                "SELECT installation, callsign, version, state FROM registrations ORDER BY asked"
            ).fetchall()


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    if PHP is None:
        pytest.skip("needs php")
    served = Site(tmp_path / "server")
    yield served
    served.stop()


def refused(state: str) -> dict[str, Any]:
    return {"ok": False, "reason": "register", "registration": state}


def test_switched_off_every_write_is_taken_as_before_and_no_database_is_made(site: Site) -> None:
    site.start()
    ident = site.seen(install_id())
    assert site.chat_say(ident)[0] == 200
    assert site.sked_add(ident, install_id())[0] == 200
    assert site.neo_say(ident)[1]["state"] == "queued"
    assert site.register(ident) == (200, {"ok": True, "registration": "not_needed"})
    assert site.state(ident) == (200, {"ok": True, "registration": "not_needed"})
    assert not site.db.exists() and not (site.site / "private" / "register").exists()
    assert not list((site.site / "private").glob("neo.sqlite*"))


def test_switched_off_a_refusal_is_the_same_bytes_as_without_the_registration(site: Site) -> None:
    site.start()
    young = site.seen(install_id(), seconds_ago=5)
    body = json.dumps({"action": "say", "token": young, "call": "OH2GBA", "text": "QRV"}).encode()
    with_it = site.request("api/v1/chat.php", body)
    (site.site / "private" / "registration.php").unlink()
    assert site.request("api/v1/chat.php", body) == with_it == (403, {"ok": False, "reason": "young"}, with_it[2])


def test_switched_on_each_write_of_an_installation_that_never_asked_is_refused_with_none(site: Site) -> None:
    site.start()
    site.on()
    ident = site.seen(install_id())
    assert site.chat_say(ident) == (403, refused("none"))
    assert site.sked_add(ident, install_id()) == (403, refused("none"))
    assert site.neo_say(ident) == (403, refused("none"))
    assert site.rows() == [], "a refusal keeps nothing"


def test_switched_on_reads_and_a_remove_are_served(site: Site) -> None:
    site.start()
    ident = site.seen(install_id())
    token = install_id()
    sked = site.sked_add(ident, token)[1]["id"]
    site.on()
    assert site.post("api/v1/chat.php", {"action": "refresh"})[0] == 200
    assert site.post("api/v1/skeds.php", {"action": "refresh"})[0] == 200
    code, answer = site.post("api/v1/skeds.php", {"action": "remove", "token": token, "id": sked})
    assert code == 200 and answer["board"]["skeds"] == []


def test_asking_keeps_one_row_asked_and_asking_again_changes_nothing(site: Site) -> None:
    site.start()
    site.on()
    ident = site.seen(install_id())
    assert site.register(ident, "oh2gba-7") == (200, {"ok": True, "registration": "asked"})
    assert site.register(ident, "OH2XYZ") == (200, {"ok": True, "registration": "asked"})
    assert site.state(ident) == (200, {"ok": True, "registration": "asked"})
    assert site.rows() == [(digest(ident), "OH2GBA-7", "0.41.0", "asked")]
    assert site.chat_say(ident) == (403, refused("asked"))
    assert site.neo_say(ident) == (403, refused("asked"))
    assert ident not in site.db.read_bytes().decode("latin-1"), "only the hash of the id is kept"


def test_an_approved_installation_writes_and_a_refused_one_stays_refused(site: Site) -> None:
    site.start()
    site.on()
    yes, no = site.seen(install_id()), site.seen(install_id())
    site.register(yes)
    site.register(no, "OH2XYZ")
    site.decide(yes, "approved")
    site.decide(no, "refused")
    assert site.chat_say(yes)[0] == 200
    assert site.sked_add(yes, install_id())[0] == 200
    assert site.neo_say(yes)[1]["state"] == "queued"
    assert site.register(yes) == (200, {"ok": True, "registration": "approved"})
    assert site.register(no, "OH2XYZ") == (200, {"ok": True, "registration": "refused"})
    assert site.sked_add(no, install_id(), "OH2XYZ") == (403, refused("refused"))
    assert site.rows()[1][3] == "refused"


def test_a_second_installation_with_the_same_call_is_its_own_row(site: Site) -> None:
    site.start()
    site.on()
    first, second = site.seen(install_id()), site.seen(install_id())
    site.register(first)
    site.decide(first, "approved")
    assert site.register(second) == (200, {"ok": True, "registration": "asked"})
    assert [row[3] for row in site.rows()] == ["approved", "asked"]
    assert site.chat_say(second) == (403, refused("asked"))


def test_the_checks_before_it_stay_in_front(site: Site) -> None:
    site.start()
    site.on()
    assert site.chat_say(install_id()) == (403, {"ok": False, "reason": "unknown"})
    assert site.register(install_id()) == (403, {"ok": False, "reason": "unknown"})
    young = site.seen(install_id(), seconds_ago=5)
    assert site.neo_say(young) == (403, {"ok": False, "reason": "young"})
    (site.site / "private" / "skeds").mkdir(exist_ok=True)
    (site.site / "private" / "skeds" / "blocked.txt").write_text("OH2BAD\n")
    assert site.register(site.seen(install_id()), "OH2BAD-5") == (403, {"ok": False, "reason": "closed"})


def test_the_owner_is_told_once_of_a_new_request(site: Site) -> None:
    site.start()
    site.on()
    (site.site / "status" / "lib").mkdir(parents=True)
    (site.site / "status" / "lib" / "notify.php").write_text(NOTIFY)
    ident = site.seen(install_id())
    site.register(ident)
    site.register(ident)
    site.state(ident)
    assert (site.folder / "site" / "told").read_text() == "t"


def test_the_brake_stops_a_flood_of_requests_from_one_address(site: Site) -> None:
    site.start()
    site.on()
    ident = site.seen(install_id())
    for _ in range(RATE_PER_ADDRESS):
        assert site.register(ident)[0] == 200
    assert site.register(ident) == (429, {"ok": False, "reason": "rate"})
    assert site.state(ident)[0] == 200, "the state is counted apart"


@pytest.mark.parametrize(
    "body",
    [
        {"installation": "x", "call": "OH2GBA"},
        {"installation": ["a"], "call": "OH2GBA"},
        {"installation": 12, "call": "OH2GBA"},
        {"call": "OH2GBA"},
        {"installation": "IDENT", "call": "OH2GBA'); DROP TABLE registrations; --"},
        {"installation": "IDENT", "call": ["OH2GBA"]},
        {"installation": "IDENT", "call": "OH2GBA", "version": 41},
        {"installation": "IDENT", "call": "OH2GBA", "version": "1'; DELETE FROM registrations; --"},
        {"installation": "IDENT", "call": "OH2GBA", "action": "approve"},
        {"action": "state", "installation": "'; --"},
    ],
)
def test_hostile_input_is_refused_and_keeps_nothing(site: Site, body: dict[str, Any]) -> None:
    site.start()
    site.on()
    ident = site.seen(install_id())
    site.register(ident)
    sent = {key: ident if value == "IDENT" else value for key, value in body.items()}
    assert site.post("api/v1/register.php", sent) == (400, {"ok": False, "reason": "bad_request"})
    assert site.rows() == [(digest(ident), "OH2GBA", "0.41.0", "asked")]


def test_a_huge_body_or_another_kind_is_refused_before_it_is_read(site: Site) -> None:
    site.start()
    site.on()
    assert site.post("api/v1/register.php", b"{" + b" " * 4096 + b"}") == (413, {"ok": False, "reason": "too_large"})
    code, answer, _ = site.request("api/v1/register.php", b"installation=x", "application/x-www-form-urlencoded")
    assert (code, answer) == (415, {"ok": False, "reason": "bad_request"})
    assert not site.db.exists()


def test_without_pdo_sqlite_the_switch_counts_as_off_and_the_log_says_so(site: Site) -> None:
    site.options = ["-n", "-d", "extension=ctype"]
    site.start()
    site.on()
    ident = site.seen(install_id())
    assert site.chat_say(ident)[0] == 200
    assert site.register(ident) == (200, {"ok": True, "registration": "not_needed"})
    assert "PDO sqlite is missing" in (site.site / "private" / "logs" / "registration.log").read_text()
    assert not site.db.exists()
