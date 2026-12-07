"""The view log of the project page (server/neo/api/v1/view.php) under PHP's web server on the loopback, in a folder
laid out as the site is: a page view and a deck read are one JSON line each in log/views-YYYY-MM.log with the
visitor's mark of the day; a robot, a bad path or anything that is no view writes nothing; every POST is answered
204 with no body; no address or user agent is kept anywhere; the zone table is what scripts/make-zones makes."""

import hashlib
import http.client
import json
import re
import shutil
import socket
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.support.phpserver import PHP, PhpServer
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
BROWSER = "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0"
OTHER = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
VIEW = {"path": "/faq.html", "ref": "https://Example.ORG/a?q=1", "w": 1280, "zone": "Europe/Helsinki", "lang": "fi"}
DECK = {
    "kind": "deck",
    "path": "/masterclass/path/index.html",
    "slide": 7,
    "slides": 19,
    "zone": "Asia/Calcutta",
    "lang": "pt-BR",
    "w": 390,
}


class Site:
    def __init__(self, folder: Path) -> None:
        self.site = folder / "site"
        (self.site / "api" / "v1").mkdir(parents=True)
        (self.site / "private").mkdir()
        (self.site / "log").mkdir()
        shutil.copy(ROOT / "server" / "neo" / "api" / "v1" / "view.php", self.site / "api" / "v1")
        shutil.copy(ROOT / "server" / "neo" / "private" / "zones.php", self.site / "private")
        self.server = PhpServer(self.site)
        self.salt = self.site / "private" / "views" / "salt"

    def post(self, body: Any, agent: str | None = BROWSER, source: str = "127.0.0.1") -> tuple[int, bytes]:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        connection = http.client.HTTPConnection("127.0.0.1", self.server.port, timeout=30, source_address=(source, 0))
        try:
            headers = {"Content-Type": "application/json", **({"User-Agent": agent} if agent is not None else {})}
            connection.request("POST", "/api/v1/view.php", body=data, headers=headers)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def lines(self) -> list[dict[str, Any]]:
        return [
            json.loads(line)
            for log in sorted((self.site / "log").glob("views-*.log"))
            for line in log.read_text(encoding="utf-8").splitlines()
        ]


@pytest.fixture
def site(tmp_path: Path) -> Iterator[Site]:
    if PHP is None:
        pytest.skip("needs php")
    served = Site(tmp_path)
    served.server.start()
    yield served
    served.server.stop()


def second_address() -> str:
    """Another loopback address for a second visitor, where the system has one."""
    try:
        with socket.socket() as probe:
            probe.bind(("127.0.0.2", 0))
    except OSError:
        pytest.skip("no second loopback address")
    return "127.0.0.2"


def mark(salt: str, address: str, agent: str) -> str:
    return hashlib.sha256(f"{salt}|{address}|{agent}".encode()).hexdigest()[:8]


def todays_salt(site: Site) -> str:
    day, salt = site.salt.read_text(encoding="utf-8").split()
    assert day == time.strftime("%Y-%m-%d", time.gmtime()) and re.fullmatch(r"[0-9a-f]{32}", salt)
    return salt


def test_a_page_view_is_one_line_with_the_agreed_keys(site: Site) -> None:
    before = int(time.time())
    assert site.post(VIEW) == (204, b"")
    [line] = site.lines()
    assert list(line) == ["t", "k", "v", "p", "l", "c", "r", "w"]
    assert before <= line["t"] <= int(time.time()) + 1 and isinstance(line["t"], int)
    assert {k: v for k, v in line.items() if k not in ("t", "v")} == {
        "k": "view",
        "p": "/faq.html",
        "l": "fi",
        "c": "FI",
        "r": "example.org",
        "w": "desktop",
    }
    assert line["v"] == mark(todays_salt(site), "127.0.0.1", BROWSER)
    assert [p.name for p in (site.site / "log").iterdir()] == [time.strftime("views-%Y-%m.log", time.gmtime())]


def test_a_deck_read_is_one_line_with_the_furthest_slide_and_the_decks_slides(site: Site) -> None:
    assert site.post(DECK) == (204, b"")
    [line] = site.lines()
    assert list(line) == ["t", "k", "v", "p", "l", "c", "r", "w", "s", "n"]
    assert {k: v for k, v in line.items() if k not in ("t", "v")} == {
        "k": "deck",
        "p": "/masterclass/path/",
        "l": "pt",
        "c": "IN",
        "r": "",
        "w": "phone",
        "s": 7,
        "n": 19,
    }


@pytest.mark.parametrize(
    ("given", "logged"),
    [
        ({"w": 599}, {"w": "phone"}),
        ({"w": 600}, {"w": "tablet"}),
        ({"w": 999.5}, {"w": "tablet"}),
        ({"w": 1000}, {"w": "desktop"}),
        ({"zone": "Mars/Olympus"}, {"c": ""}),
        ({"zone": 120}, {"c": ""}),
        ({"lang": "english"}, {"l": ""}),
        ({"lang": "EN-gb"}, {"l": "en"}),
        ({"ref": "https://neo.oh2gba.eu/faq.html"}, {"r": ""}),
        ({"ref": None}, {"r": ""}),
        ({"ref": "not a link"}, {"r": ""}),
        ({"ref": "https://" + "a" * 58 + ".fi/"}, {"r": ""}),
        ({"ref": "https://" + "A" * 57 + ".fi:8443/x"}, {"r": "a" * 57 + ".fi"}),
        ({"path": "/"}, {"p": "/"}),
        ({"path": "/index.html"}, {"p": "/"}),
        ({"path": "/" + "a" * 119}, {"p": "/" + "a" * 119}),
        ({"load": 512, "tz": 120, "dwell": 30, "who": "abc"}, {"p": "/faq.html"}),
    ],
)
def test_each_field_is_kept_in_its_agreed_form(site: Site, given: dict[str, Any], logged: dict[str, Any]) -> None:
    assert site.post({**VIEW, **given}) == (204, b"")
    [line] = site.lines()
    assert {k: line[k] for k in logged} == logged
    assert set(line) == {"t", "k", "v", "p", "l", "c", "r", "w"}


def test_the_referrer_of_the_site_itself_is_no_referrer(site: Site) -> None:
    site.post({**VIEW, "ref": f"http://127.0.0.1:{site.server.port}/index.html"})
    assert site.lines()[0]["r"] == ""


@pytest.mark.parametrize(
    "agent",
    [
        None,
        "",
        "   ",
        "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "Mozilla/5.0 (compatible; bingbot/2.0)",
        "Mozilla/5.0 (compatible; Yahoo! Slurp)",
        "Baiduspider",
        "SomeCrawler/1.0",
        "Mozilla/5.0 HeadlessChrome/120.0",
        "facebookexternalhit/1.1 Preview",
        "UptimeRobot/2.0 MONITOR",
    ],
)
def test_a_robot_or_no_user_agent_writes_nothing(site: Site, agent: str | None) -> None:
    assert site.post(VIEW, agent) == (204, b"")
    assert site.lines() == []


@pytest.mark.parametrize(
    "path",
    [None, "", "faq.html", "/a b", "/a?b=1", "/a#b", "/ä", "/a\n", "/" + "a" * 120, 5, ["/"], {"p": "/"}],
)
def test_a_bad_path_writes_nothing(site: Site, path: Any) -> None:
    assert site.post({**VIEW, "path": path}) == (204, b"")
    assert site.post({k: v for k, v in VIEW.items() if k != "path"}) == (204, b"")
    assert site.lines() == []


@pytest.mark.parametrize(
    "changed",
    [
        {"slide": 0},
        {"slide": 20},
        {"slides": 201, "slide": 1},
        {"slide": "3"},
        {"slide": True},
        {"slides": 19.0},
        {"slide": None},
        {"kind": "dwell"},
        {"kind": 1},
    ],
)
def test_a_deck_read_that_is_not_one_writes_nothing(site: Site, changed: dict[str, Any]) -> None:
    assert site.post({**DECK, **changed}) == (204, b"")
    assert site.lines() == []


@pytest.mark.parametrize(
    "body",
    [b"", b"not json", b"[1, 2]", b"{}", b'"/faq.html"', b"\xff\xfe", json.dumps({**VIEW, "x": "a" * 2100}).encode()],
)
def test_what_is_no_view_is_answered_204_and_writes_nothing(site: Site, body: bytes) -> None:
    assert site.post(body) == (204, b"")
    assert site.lines() == []


def test_another_method_is_refused_without_a_body(site: Site) -> None:
    connection = http.client.HTTPConnection("127.0.0.1", site.server.port, timeout=30)
    connection.request("GET", "/api/v1/view.php", headers={"User-Agent": BROWSER})
    response = connection.getresponse()
    assert (response.status, response.read()) == (405, b"")
    connection.close()
    assert site.lines() == []


def test_the_mark_is_one_visitors_for_the_day_and_another_for_another_visitor(site: Site) -> None:
    site.post(VIEW)
    site.post({**VIEW, "path": "/first-test.html"})
    site.post(VIEW, OTHER)
    site.post(VIEW, BROWSER, second_address())
    first, again, other_agent, other_address = (line["v"] for line in site.lines())
    assert first == again
    assert len({first, other_agent, other_address}) == 3
    salt = todays_salt(site)
    assert other_agent == mark(salt, "127.0.0.1", OTHER) and other_address == mark(salt, "127.0.0.2", BROWSER)


def test_the_salt_of_another_day_is_replaced_and_the_mark_changes_with_it(site: Site) -> None:
    site.salt.parent.mkdir()
    old = "0123456789abcdef0123456789abcdef"
    site.salt.write_text(f"2000-01-01 {old}\n", encoding="utf-8")
    site.post(VIEW)
    salt = todays_salt(site)
    assert salt != old
    [line] = site.lines()
    assert line["v"] == mark(salt, "127.0.0.1", BROWSER) != mark(old, "127.0.0.1", BROWSER)
    today = time.strftime("%Y-%m-%d", time.gmtime())
    site.salt.write_text(f"{today} {old}\n", encoding="utf-8")
    site.post(VIEW)
    assert site.lines()[-1]["v"] == mark(old, "127.0.0.1", BROWSER), "today's salt is kept"
    assert (site.salt.parent / ".htaccess").read_text(encoding="utf-8") == "Require all denied\n"


def test_no_address_or_user_agent_is_kept_in_any_file(site: Site) -> None:
    site.post(VIEW)
    site.post(DECK, OTHER, second_address())
    site.post(VIEW, "Googlebot/2.1")
    kept = b"".join(path.read_bytes() for path in site.site.rglob("*") if path.is_file())
    for secret in ("127.0.0.1", "127.0.0.2", BROWSER, OTHER, "Mozilla", "Googlebot", "iPhone"):
        assert secret.encode() not in kept, secret
    assert len(site.lines()) == 2


def test_the_zone_table_is_what_make_zones_makes() -> None:
    table = (ROOT / "server" / "neo" / "private" / "zones.php").read_text(encoding="utf-8")
    made = subprocess.run(
        [str(ROOT / "scripts" / "make-zones"), "-"], capture_output=True, text=True, check=True
    ).stdout
    version = re.compile(r"from tzdata (\S+)\.")
    kept, now = version.search(table), version.search(made)
    assert kept is not None and now is not None
    if kept.group(1) != now.group(1):
        pytest.skip(f"the table is of tzdata {kept.group(1)}, this machine has {now.group(1)}")
    assert made == table


def test_the_zone_table_names_one_country_for_each_zone_and_the_old_names_browsers_give() -> None:
    table = (ROOT / "server" / "neo" / "private" / "zones.php").read_text(encoding="utf-8")
    rows = dict(re.findall(r"^    '([A-Za-z0-9/_+-]+)' => '([A-Z]{2})',$", table, re.M))
    assert len(rows) == table.count(" => ") > 400
    for zone, country in [
        ("Europe/Helsinki", "FI"),
        ("Europe/Oslo", "NO"),
        ("Europe/Berlin", "DE"),
        ("America/New_York", "US"),
        ("Asia/Calcutta", "IN"),
        ("Asia/Kolkata", "IN"),
        ("Europe/Kiev", "UA"),
        ("Australia/Sydney", "AU"),
    ]:
        assert rows[zone] == country, zone


def test_one_address_writes_three_hundred_views_a_day_and_another_address_still_writes(site: Site) -> None:
    site.post(VIEW)
    salt = todays_salt(site)
    today = time.strftime("%Y-%m-%d", time.gmtime())
    key = hashlib.sha256(salt.encode() + b"|rate|" + socket.inet_aton("127.0.0.1")).hexdigest()[:16]
    rate = site.salt.parent / "rate.json"
    assert json.loads(rate.read_text()) == {"day": today, "n": {key: 1}}, "only a hash under the day's salt"
    rate.write_text(json.dumps({"day": today, "n": {key: 299}}))
    for _ in range(3):
        assert site.post(VIEW) == (204, b"")
    assert len(site.lines()) == 2, "the 300th is written, the next are not"
    site.post(VIEW, BROWSER, second_address())
    assert len(site.lines()) == 3
    rate.write_text(json.dumps({"day": "2000-01-01", "n": {key: 300}}))
    site.post(VIEW)
    assert len(site.lines()) == 4, "a new day counts anew"
