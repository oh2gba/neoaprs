"""The sked board of the project's server (server/neo/api/v1/skeds.php) under PHP's web server on
the loopback in a folder laid out as the site is: an add is kept in a file of its own and the board
is written without the token.
"""

import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
PHP = shutil.which("php")
ID = re.compile(r"^[0-9a-f]{12}$")
HOUR = datetime.timedelta(hours=1)
DAY = datetime.timedelta(days=1)
DIAL = "7.0541 MHz USB"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def at(offset: datetime.timedelta) -> str:
    """The instant `offset` from now, to the minute, as the board writes it."""
    now = datetime.datetime.now(datetime.UTC).replace(second=0, microsecond=0)
    return (now + offset).strftime("%Y-%m-%dT%H:%M:%SZ")


def token() -> str:
    """A token as an installation makes it: made here, for this test."""
    return secrets.token_hex(16)


class Endpoint:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.site = folder / "site"
        self.board = self.site / "skeds.json"
        self.stored = self.site / "private" / "skeds"
        self.process: subprocess.Popen[bytes] | None = None
        self.port = free_port()
        # the id the update check sends, seen by version.php an hour ago: the board takes its adds
        self.installation = token()

    def start(self, workers: int = 1) -> None:
        (self.site / "api" / "v1").mkdir(parents=True)
        shutil.copy(ROOT / "server" / "neo" / "api" / "v1" / "skeds.php", self.site / "api" / "v1" / "skeds.php")
        (self.site / "private").mkdir()
        shutil.copy(ROOT / "server" / "neo" / "private" / "endpoint.php", self.site / "private" / "endpoint.php")
        self.seen(self.installation, 3600)
        environment = {"PATH": os.environ["PATH"], **({"PHP_CLI_SERVER_WORKERS": str(workers)} if workers > 1 else {})}
        assert PHP is not None
        for _ in range(3):
            self.process = subprocess.Popen(
                [PHP, "-S", f"127.0.0.1:{self.port}", "-t", str(self.site)],
                env=environment,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            deadline = time.monotonic() + 10
            while time.monotonic() < deadline and self.process.poll() is None:
                try:
                    socket.create_connection(("127.0.0.1", self.port), timeout=0.2).close()
                    return
                except OSError:
                    time.sleep(0.05)
            if self.process.poll() is None:
                break
            self.port = free_port()
        raise AssertionError("php did not start")

    def stop(self) -> None:
        if self.process is not None:
            self.process.terminate()
            self.process.wait(10)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/api/v1/skeds.php"

    def post(self, body: object, kind: str = "application/json", method: str = "POST") -> tuple[int, dict[str, Any]]:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        request = urllib.request.Request(self.url, data=data, method=method, headers={"Content-Type": kind})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                assert (
                    response.headers["Content-Type"] == "application/json; charset=utf-8"
                    and response.headers["Cache-Control"] == "no-store"
                )
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as e:
            assert e.headers["Content-Type"] == "application/json; charset=utf-8"
            return e.code, json.loads(e.read())

    def seen(self, installation: str, seconds_ago: float) -> None:
        """The update check saw this installation id `seconds_ago` (version.php's file)."""
        ids = self.site / "private" / "ids"
        ids.mkdir(parents=True, exist_ok=True)
        (ids / hashlib.sha256(installation.encode()).hexdigest()).write_text(str(int(time.time() - seconds_ago)))

    def add(self, key: str, **over: object) -> tuple[int, dict[str, Any]]:
        return self.post(
            {
                "action": "add",
                "token": key,
                "installation": self.installation,
                "call": "OH2GBA",
                "from": at(HOUR),
                "to": at(3 * HOUR),
                "dial": DIAL,
                "note": "Mercury, 10 W",
                **over,
            }
        )

    def remove(self, key: str, sked: object) -> tuple[int, dict[str, Any]]:
        return self.post({"action": "remove", "token": key, "id": sked})

    def refresh(self) -> tuple[int, dict[str, Any]]:
        return self.post({"action": "refresh"})

    def served(self, name: str = "skeds.json") -> dict[str, Any]:
        """The board (or the past tests, skeds-past.json) as a reader gets it: the static file, not PHP."""
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/{name}", timeout=10) as response:
            return dict(json.loads(response.read()))

    def raw(self, body: object) -> bytes:
        """The bytes of an accepted request's answer."""
        request = urllib.request.Request(
            self.url, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return bytes(response.read())

    def past(self) -> list[str]:
        """The ids of the past tests a refresh that asks for them is answered with."""
        code, answer = self.post({"action": "refresh", "past": True})
        assert code == 200 and answer["past"] == self.served("skeds-past.json")
        return [row["id"] for row in answer["past"]["past"]]

    def files(self) -> list[str]:
        return sorted(p.name for p in self.stored.glob("*.json") if p.name not in ("rate.json", "refresh.json"))

    def keep(
        self, sked: str, call: str = "OH2GBA", start: str | None = None, end: str | None = None, key: str | None = None
    ) -> None:
        """A stored sked written as the endpoint writes it, for a board that would take many
        requests to fill."""
        self.stored.mkdir(parents=True, exist_ok=True)
        row = {
            "id": sked,
            "call": call,
            "from": start or at(HOUR),
            "to": end or at(2 * HOUR),
            "dial": DIAL,
            "note": "",
            "token": hashlib.sha256((key or token()).encode()).hexdigest(),
            "posted": at(-HOUR),
        }
        (self.stored / f"{sked}.json").write_text(json.dumps(row), encoding="utf-8")

    def due(self) -> None:
        """Make the next write the cleanup's, as ten minutes after the last one."""
        (self.stored / "cleaned").unlink(missing_ok=True)

    def counted(self) -> int:
        path = self.stored / "rate.json"
        return (
            sum(len(times) for times in json.loads(path.read_text(encoding="utf-8")).values()) if path.exists() else 0
        )


@pytest.fixture
def endpoint(tmp_path: Path) -> Iterator[Endpoint]:
    if PHP is None:
        pytest.skip("needs php")
    served = Endpoint(tmp_path / "server")
    served.folder.mkdir()
    yield served
    served.stop()


def test_an_add_is_kept_in_its_own_file_and_the_board_is_written_beside_the_site_without_the_token(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    key = token()
    start, end = at(HOUR), at(3 * HOUR)
    code, answer = endpoint.add(key, call="oh2gba-0", **{"from": start, "to": end})
    sked = str(answer["id"])
    assert code == 200 and answer["ok"] is True and ID.match(sked)
    board = answer["board"]
    assert (
        board["v"] == 1
        and board["closed"] is False
        and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", board["written"])
    )
    assert board["skeds"] == [
        {"id": sked, "call": "OH2GBA", "from": start, "to": end, "dial": DIAL, "note": "Mercury, 10 W"}
    ]
    assert json.loads(endpoint.board.read_text(encoding="utf-8")) == board == endpoint.served()
    kept = json.loads((endpoint.stored / f"{sked}.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(key.encode()).hexdigest()
    assert kept["token"] == digest and kept["call"] == "OH2GBA" and kept["from"] == start
    for text in (endpoint.board.read_text(encoding="utf-8"), json.dumps(answer)):
        assert key not in text and digest not in text and "token" not in text
    assert not list(endpoint.site.rglob("*.part")), "no half-written file is left"
    assert (endpoint.stored / ".htaccess").read_text(encoding="utf-8") == "Require all denied\n"


def test_the_same_sked_posted_again_is_answered_with_its_id(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    first = endpoint.add(key)[1]["id"]
    assert endpoint.add(key)[1]["id"] == first and endpoint.files() == [f"{first}.json"]
    assert endpoint.add(token())[1]["id"] != first, "another installation's is a sked of its own"


def test_every_suggested_dial_is_taken_since_the_board_takes_any_dial_of_the_form(endpoint: Endpoint) -> None:
    """The board keeps no list of bands: a dial of the form is taken, so the project's list
    (site/frequencies.json) needs nothing here, 80 m's dial with its one digit before the point
    among them."""
    endpoint.start()
    dials = [
        entry["dial"]
        for entry in json.loads((ROOT / "site" / "frequencies.json").read_text(encoding="utf-8"))["frequencies"]
    ]
    assert "3.5850 MHz USB" in dials
    for dial in dials:
        code, answer = endpoint.add(token(), dial=dial)
        assert code == 200 and answer["ok"] is True, dial
    assert sorted(row["dial"] for row in endpoint.served()["skeds"]) == sorted(dials)


def test_only_the_token_that_posted_removes_and_a_wrong_one_is_counted(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    sked = str(endpoint.add(key)[1]["id"])
    before = endpoint.counted()
    assert endpoint.remove(token(), sked) == (403, {"ok": False, "reason": "not_yours"})
    assert endpoint.files() == [f"{sked}.json"] and endpoint.counted() == before + 1
    code, answer = endpoint.remove(key, sked)
    assert code == 200 and answer["ok"] is True and answer["board"]["skeds"] == [] and endpoint.served()["skeds"] == []
    assert endpoint.files() == [] and endpoint.counted() == before + 1, "a remove with the right token is not counted"
    code, answer = endpoint.remove(key, sked)
    assert code == 200 and answer["board"]["skeds"] == [], "an id that is gone is answered with the board"


@pytest.mark.parametrize(
    "over",
    [
        {"token": token() + "\n"},
        {"from": at(2 * HOUR) + "\n"},
        {"token": None},
        {"token": "abc"},
        {"token": "G" * 32},
        {"token": "A" * 32},
        {"token": 12345},
        {"call": None},
        {"call": "N0CALL"},
        {"call": "OH"},
        {"call": "ABCDEF"},
        {"call": "123456"},
        {"call": "OH2GBA-16"},
        {"call": "OH2GBA/P"},
        {"call": "OH2GBAXX"},
        {"call": ["OH2GBA"]},
        {"dial": None},
        {"dial": "7.0541 MHz"},
        {"dial": "7.0541 MHz FM"},
        {"dial": "145.800 MHz USB"},
        {"dial": "7,0541 MHz USB"},
        {"dial": 7.0541},
        {"from": None},
        {"from": "2026-02-30T10:00:00Z"},
        {"from": "2026-11-14T18:00:00"},
        {"from": "2026-11-14 18:00:00Z"},
        {"from": "2026-11-14T18:00:00+02:00"},
        {"from": 1790000000},
        {"to": "2026-11-14T24:00:00Z"},
        {"from": at(2 * HOUR), "to": at(2 * HOUR)},
        {"from": at(3 * HOUR), "to": at(2 * HOUR)},
        {"note": 5},
        {"note": ["a"]},
        {"action": "change"},
        {"action": None},
    ],
)
def test_what_is_not_a_sked_is_a_bad_request_and_nothing_is_kept(endpoint: Endpoint, over: dict[str, object]) -> None:
    endpoint.start()
    assert endpoint.add(token(), **over) == (400, {"ok": False, "reason": "bad_request"}), over
    assert endpoint.files() == []


@pytest.mark.parametrize(
    "body",
    [
        b"",
        b"not json",
        b"[1, 2]",
        b'"add"',
        b"{}",
        b'{"action": "add"',
        b'{"action": "add", "a": {"b": {"c": {"d": 1}}}}',
    ],
)
def test_a_body_that_is_no_request_is_a_bad_request(endpoint: Endpoint, body: bytes) -> None:
    endpoint.start()
    assert endpoint.post(body) == (400, {"ok": False, "reason": "bad_request"})


def test_an_id_with_a_line_end_is_no_id(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    sked = str(endpoint.add(key)[1]["id"])
    code, answer = endpoint.remove(key, sked + "\n")
    assert (code, answer.get("reason")) == (400, "bad_request")
    assert endpoint.files() == [f"{sked}.json"]


def test_a_note_that_is_not_utf8_is_a_bad_request(endpoint: Endpoint) -> None:
    endpoint.start()
    body = (
        b'{"action": "add", "token": "'
        + token().encode()
        + b'", "installation": "'
        + endpoint.installation.encode()
        + b'", "call": "OH2GBA", "from": "'
        + at(HOUR).encode()
        + b'", "to": "'
        + at(2 * HOUR).encode()
        + b'", "dial": "7.0541 MHz USB", "note": "\xff\xfe"}'
    )
    assert endpoint.post(body) == (400, {"ok": False, "reason": "bad_request"})


def test_the_server_clock_refuses_the_past_the_far_and_the_long(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    assert endpoint.add(key, **{"from": at(-3 * HOUR), "to": at(-HOUR)}) == (422, {"ok": False, "reason": "past"})
    assert endpoint.add(key, **{"from": at(31 * DAY), "to": at(31 * DAY + HOUR)}) == (
        422,
        {"ok": False, "reason": "too_far"},
    )
    assert endpoint.add(key, **{"from": at(HOUR), "to": at(HOUR + DAY + datetime.timedelta(minutes=30))}) == (
        422,
        {"ok": False, "reason": "too_long"},
    )
    assert endpoint.files() == []
    assert endpoint.add(key, **{"from": at(-HOUR), "to": at(HOUR)})[0] == 200, "a sked that runs now is taken"
    assert endpoint.add(key, **{"from": at(29 * DAY), "to": at(29 * DAY + DAY)})[0] == 200, "24 hours, 29 days ahead"


def test_a_token_has_five_skeds_to_come(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    answers = [
        endpoint.add(key, call=f"OH{n}ABC", **{"from": at((n + 1) * HOUR), "to": at((n + 2) * HOUR)}) for n in range(6)
    ]
    assert [code for code, _ in answers] == [200] * 5 + [409] and answers[5][1] == {"ok": False, "reason": "full"}
    assert endpoint.add(token())[0] == 200, "another installation still posts under the same call"


def test_a_call_has_ten_skeds_to_come_whatever_its_ssid_and_the_board_a_hundred(endpoint: Endpoint) -> None:
    endpoint.start()
    for n in range(10):
        endpoint.keep(f"{n:012x}", call="OH2GBA" if n % 2 else "OH2GBA-7")
    assert endpoint.add(token(), call="OH2GBA-9") == (409, {"ok": False, "reason": "full"})
    assert endpoint.add(token(), call="OH2XYZ")[0] == 200
    for n in range(10, 99):
        endpoint.keep(f"{n:012x}", call=f"OH{n % 10}A{n:02d}")
    assert len(endpoint.files()) == 100
    assert endpoint.add(token(), call="OH3ABC") == (409, {"ok": False, "reason": "full"})


def test_a_call_has_five_planned_tests_whatever_its_ssid_until_one_has_passed_or_is_withdrawn(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    hours = lambda n: {"from": at((2 * n + 1) * HOUR), "to": at((2 * n + 2) * HOUR)}  # noqa: E731
    first = token()
    _, posted = endpoint.add(first, **hours(0))
    for n in range(1, 5):
        assert endpoint.add(token(), call="OH2GBA-7" if n % 2 else "OH2GBA", **hours(n))[0] == 200
    endpoint.keep("0000000000aa", start=at(-3 * HOUR), end=at(-2 * HOUR))  # (a test that has passed counts not)
    sixth = token()
    assert endpoint.add(sixth, call="OH2GBA-9", **hours(5)) == (409, {"ok": False, "reason": "call_full"})
    assert endpoint.add(sixth, call="OH2GBA-9", **hours(2))[0] == 200, "(joining one of the five adds no test)"
    assert endpoint.add(token(), call="OH2XYZ", **hours(5))[0] == 200, "(another call)"
    assert endpoint.remove(first, posted["id"])[0] == 200
    assert endpoint.add(sixth, call="OH2GBA-9", **hours(5))[0] == 200, "(one was withdrawn)"


def test_the_board_is_sorted_by_its_start_and_holds_a_hundred_rows(endpoint: Endpoint) -> None:
    endpoint.start()
    for n in range(105):
        endpoint.keep(
            f"{n:012x}", call=f"OH{n % 10}A{n % 100:02d}", start=at((105 - n) * HOUR), end=at((106 - n) * HOUR)
        )
    code, answer = endpoint.refresh()
    rows = answer["board"]["skeds"]
    assert code == 200 and len(rows) == 100 and [row["from"] for row in rows] == sorted(row["from"] for row in rows)
    assert rows[0]["id"] == f"{104:012x}"


def test_an_ended_sked_leaves_the_board_at_the_next_write_and_is_a_past_test_with_the_calls_that_joined(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    key = token()
    ended, running = (
        str(endpoint.add(key)[1]["id"]),
        str(endpoint.add(key, **{"from": at(-HOUR), "to": at(HOUR)})[1]["id"]),
    )
    joined = str(endpoint.add(token(), call="OH2XYZ", note="")[1]["id"])
    for sked in (ended, joined):
        path = endpoint.stored / f"{sked}.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(
            json.dumps(row | {"from": at(-3 * HOUR), "to": at(-datetime.timedelta(minutes=1))}), encoding="utf-8"
        )
    code, answer = endpoint.refresh()
    assert code == 200 and [row["id"] for row in answer["board"]["skeds"]] == [running] and "past" not in answer
    assert [row["id"] for row in endpoint.served()["skeds"]] == [running]
    past = endpoint.served("skeds-past.json")
    assert set(past) == {"v", "written", "past"} and past["v"] == 1
    assert sorted((row["id"], row["call"], row["note"]) for row in past["past"]) == sorted(
        [(ended, "OH2GBA", "Mercury, 10 W"), (joined, "OH2XYZ", "")]
    ), "one test: who posted it and who joined, with the note"
    assert all(set(row) == {"id", "call", "from", "to", "dial", "note"} for row in past["past"])
    assert endpoint.files() == sorted(f"{s}.json" for s in (ended, running, joined)), "kept for 30 days"
    for text in (json.dumps(past), (endpoint.site / "skeds-past.json").read_text(encoding="utf-8")):
        assert key not in text and "token" not in text and "posted" not in text


def test_an_old_readers_board_and_answers_are_byte_for_byte_what_they_were(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    endpoint.keep("0000000000a1", call="OH2XYZ", start=at(-3 * HOUR), end=at(-HOUR))
    sked = str(endpoint.add(key)[1]["id"])
    start, end = at(HOUR), at(3 * HOUR)
    board = endpoint.board.read_bytes()
    written = json.loads(board)["written"]
    rows = f'[{{"id":"{sked}","call":"OH2GBA","from":"{start}","to":"{end}","dial":"{DIAL}","note":"Mercury, 10 W"}}]'
    assert board == f'{{"v":1,"written":"{written}","closed":false,"skeds":{rows}}}\n'.encode()
    for request in ({"action": "refresh"}, {"action": "remove", "token": token(), "id": "0000000000a1"}):
        answer = endpoint.raw(request)
        board = endpoint.board.read_bytes()
        assert answer == b'{"ok":true,"board":' + board.rstrip(b"\n") + b"}\n", request
    again = endpoint.raw(
        {
            "action": "add",
            "token": key,
            "installation": endpoint.installation,
            "call": "OH2GBA",
            "from": start,
            "to": end,
            "dial": DIAL,
            "note": "Mercury, 10 W",
        }
    )
    assert again == f'{{"ok":true,"id":"{sked}","board":'.encode() + endpoint.board.read_bytes().rstrip(b"\n") + b"}\n"
    for other in (False, 1, "true", None):
        assert "past" not in endpoint.post({"action": "refresh", "past": other})[1], other
    assert endpoint.past() == ["0000000000a1"]


def test_a_past_test_goes_thirty_days_after_its_end(endpoint: Endpoint) -> None:
    endpoint.start()
    day = datetime.timedelta(days=30)
    endpoint.keep("0000000000b1", start=at(-day - 2 * HOUR), end=at(-day - datetime.timedelta(minutes=1)))
    endpoint.keep("0000000000b2", start=at(-day + HOUR), end=at(-day + 2 * HOUR))
    assert endpoint.past() == ["0000000000b2"] and endpoint.files() == ["0000000000b2.json"]


def test_twenty_one_past_tests_are_listed_as_the_twenty_newest_by_their_end(endpoint: Endpoint) -> None:
    endpoint.start()
    for n in range(21):
        endpoint.keep(
            f"{n:012x}", call=f"OH{n % 10}A{n:02d}", start=at(-(2 * n + 3) * HOUR), end=at(-(2 * n + 1) * HOUR)
        )
    assert endpoint.past() == [f"{n:012x}" for n in range(20)]
    assert len(endpoint.files()) == 21, "the 21st is kept, only not listed"


def test_the_past_tests_are_the_ones_and_in_the_order_the_daemon_lists(endpoint: Endpoint) -> None:
    endpoint.start()
    for case in vectors()["sked_past"]:
        for kept in endpoint.stored.glob("*.json"):
            if kept.name != "rate.json":
                kept.unlink()
        for ident, call, start, end, dial in case["skeds"]:
            endpoint.keep(ident, call=call, start=at(start * HOUR), end=at(end * HOUR))
            path = endpoint.stored / f"{ident}.json"
            path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")) | {"dial": dial}), encoding="utf-8")
        assert endpoint.past() == case["listed"], case


def test_a_sked_withdrawn_before_it_began_is_gone_and_one_withdrawn_while_it_ran_ends_then_as_a_past_test(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    key = token()
    planned = str(endpoint.add(key)[1]["id"])
    running = str(endpoint.add(key, **{"from": at(-HOUR), "to": at(HOUR)})[1]["id"])
    assert endpoint.remove(key, planned)[0] == 200 and endpoint.past() == []
    assert f"{planned}.json" not in endpoint.files()
    before = time.time()
    code, answer = endpoint.post({"action": "remove", "token": key, "id": running, "past": True})
    assert code == 200 and answer["board"]["skeds"] == []
    (row,) = answer["past"]["past"]
    ended = datetime.datetime.strptime(row["to"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.UTC).timestamp()
    assert row["id"] == running and row["from"] == at(-HOUR) and before - 2 <= ended <= time.time() + 1


def test_a_past_test_cannot_be_withdrawn_and_a_blocked_calls_past_tests_go(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    endpoint.keep("0000000000c1", start=at(-3 * HOUR), end=at(-HOUR), key=key)
    endpoint.keep("0000000000c2", call="OH2XYZ", start=at(-3 * HOUR), end=at(-HOUR))
    code, answer = endpoint.remove(key, "0000000000c1")
    assert code == 200 and answer["board"]["skeds"] == [] and endpoint.past() == ["0000000000c1", "0000000000c2"]
    (endpoint.stored / "blocked.txt").write_text("OH2XYZ\n", encoding="utf-8")
    assert endpoint.past() == ["0000000000c1"], "left out at once"
    assert len(endpoint.files()) == 2, "the file goes at the next cleanup, not at every write"
    endpoint.due()
    assert endpoint.past() == ["0000000000c1"] and endpoint.files() == ["0000000000c1.json"]


def test_files_no_longer_listed_are_removed_at_most_every_ten_minutes(endpoint: Endpoint) -> None:
    endpoint.start()
    day = datetime.timedelta(days=30)
    endpoint.keep("0000000000d1", start=at(-HOUR), end=at(HOUR))
    assert endpoint.refresh()[0] == 200
    cleaned = endpoint.stored / "cleaned"
    stamp = cleaned.stat().st_mtime
    endpoint.keep("0000000000d2", start=at(-day - 2 * HOUR), end=at(-day - HOUR))
    assert endpoint.past() == [] and "0000000000d2.json" in endpoint.files(), "left out, kept until the cleanup"
    assert cleaned.stat().st_mtime == stamp
    os.utime(cleaned, (stamp - 601, stamp - 601))
    assert endpoint.past() == [] and endpoint.files() == ["0000000000d1.json"]
    assert cleaned.stat().st_mtime > stamp - 601


def test_a_refresh_is_counted_for_its_address_apart_from_the_adds(endpoint: Endpoint) -> None:
    endpoint.start()
    for _ in range(60):
        assert endpoint.refresh()[0] == 200
    assert endpoint.refresh() == (429, {"ok": False, "reason": "rate"})
    assert endpoint.counted() == 0 and endpoint.add(token())[0] == 200, "the adds' share is untouched"
    rates = json.loads((endpoint.stored / "refresh.json").read_text(encoding="utf-8"))
    assert len(rates) == 1 and all(re.fullmatch(r"[0-9a-f]{16}", k) for k in rates), "only the hash"
    path = endpoint.stored / "refresh.json"
    path.write_text(json.dumps({k: [int(time.time()) - 3700] * 60 for k in rates}), encoding="utf-8")
    assert endpoint.refresh()[0] == 200, "the hour gives the share back"


def test_past_tests_beyond_a_thousand_are_removed_oldest_first(endpoint: Endpoint) -> None:
    endpoint.start()
    for n in range(1003):
        endpoint.keep(
            f"{n:012x}",
            start=at(-(n + 2) * datetime.timedelta(minutes=10)),
            end=at(-(n + 1) * datetime.timedelta(minutes=10)),
        )
    assert len(endpoint.past()) == 20
    assert endpoint.files() == [f"{n:012x}.json" for n in range(1000)]


def test_a_stored_file_that_is_not_a_sked_of_ours_is_dropped(endpoint: Endpoint) -> None:
    endpoint.start()
    endpoint.stored.mkdir(parents=True)
    (endpoint.stored / "0123456789ab.json").write_text('{"id": "ffffffffffff", "call": "OH2GBA"}', encoding="utf-8")
    (endpoint.stored / "aaaaaaaaaaaa.json").write_text("not json", encoding="utf-8")
    endpoint.keep("bbbbbbbbbbbb", call="<b>x</b>")
    assert endpoint.refresh()[1]["board"]["skeds"] == [] and endpoint.files() == []


def test_the_closed_switch_refuses_every_add_and_the_board_says_so(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    sked = str(endpoint.add(key)[1]["id"])
    (endpoint.stored / "closed").write_text("", encoding="utf-8")
    assert endpoint.add(key, note="another") == (403, {"ok": False, "reason": "closed"})
    code, answer = endpoint.refresh()
    assert code == 200 and answer["board"]["closed"] is True and endpoint.served()["closed"] is True
    assert endpoint.remove(key, sked)[0] == 200, "what is there can still be deleted"
    (endpoint.stored / "closed").unlink()
    assert endpoint.add(key)[0] == 200 and endpoint.served()["closed"] is False


def test_a_blocked_call_cannot_add_and_its_skeds_go_at_the_next_write(endpoint: Endpoint) -> None:
    endpoint.start()
    kept = str(endpoint.add(token(), call="OH2XYZ")[1]["id"])
    endpoint.keep("cccccccccccc", call="OH2GBA-7")
    (endpoint.stored / "blocked.txt").write_text("# made up\noh2gba\n", encoding="utf-8")
    assert endpoint.add(token(), call="OH2GBA-5") == (403, {"ok": False, "reason": "closed"})
    endpoint.due()
    assert [row["id"] for row in endpoint.refresh()[1]["board"]["skeds"]] == [kept] and endpoint.files() == [
        f"{kept}.json"
    ]


def test_an_address_has_ten_adds_an_hour_and_only_its_hash_is_kept(endpoint: Endpoint) -> None:
    endpoint.start()
    key = token()
    sked = str(endpoint.add(key)[1]["id"])
    for n in range(9):
        assert endpoint.add(token(), call=f"OH{n}XYZ")[0] == 200
    body = json.dumps(
        {
            "action": "add",
            "token": token(),
            "installation": endpoint.installation,
            "call": "OH2XYZ",
            "from": at(HOUR),
            "to": at(2 * HOUR),
            "dial": DIAL,
        }
    ).encode()
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(
            urllib.request.Request(endpoint.url, data=body, headers={"Content-Type": "application/json"}), timeout=10
        )
    assert (
        e.value.code == 429
        and json.loads(e.value.read()) == {"ok": False, "reason": "rate"}
        and e.value.headers["Retry-After"] == "3600"
    )
    assert endpoint.refresh()[0] == 200, "a refresh is not held"
    assert endpoint.remove(token(), sked) == (429, {"ok": False, "reason": "rate"}), "a wrong token is held too"
    assert endpoint.remove(key, sked)[0] == 200, "the right token is not held"
    kept = "".join(p.read_text(encoding="utf-8", errors="replace") for p in endpoint.site.rglob("*") if p.is_file())
    assert "127.0.0.1" not in kept, "the address is written nowhere"
    rates = json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8"))
    assert len(rates) == 1 and all(re.fullmatch(r"[0-9a-f]{16}", k) for k in rates)
    path = endpoint.stored / "rate.json"
    path.write_text(json.dumps({k: [int(time.time()) - 3700] * 10 for k in rates}), encoding="utf-8")
    assert endpoint.add(token(), call="OH2XYZ")[0] == 200, "the hour gives the share back"


def test_a_flood_of_cheap_requests_cannot_keep_the_moderator_from_making_the_board_again(endpoint: Endpoint) -> None:
    endpoint.start()
    for _ in range(30):
        assert endpoint.refresh()[0] == 200
        assert endpoint.post({"action": "add"}) == (400, {"ok": False, "reason": "bad_request"})
        assert endpoint.add(token(), **{"from": at(-3 * HOUR), "to": at(-HOUR)}) == (
            422,
            {"ok": False, "reason": "past"},
        )
    assert endpoint.counted() == 0, (
        "a refresh, and an add that is not well formed or not within the times, are not counted"
    )
    key = token()
    sked = str(endpoint.add(key)[1]["id"])
    assert endpoint.counted() == 1
    endpoint.stored.joinpath("rate.json").write_text(
        json.dumps({f"{n:016x}": [int(time.time())] * 10 for n in range(6)}), encoding="utf-8"
    )
    assert endpoint.add(token(), call="OH2XYZ") == (429, {"ok": False, "reason": "rate"}), (
        "the share of the hour is used up by others"
    )
    (endpoint.stored / f"{sked}.json").unlink()
    (endpoint.stored / "closed").write_text("", encoding="utf-8")
    code, answer = endpoint.refresh()
    assert (
        code == 200
        and answer["board"]["skeds"] == []
        and answer["board"]["closed"] is True
        and endpoint.served() == answer["board"]
    ), "the moderator's rm and close reach the board"


def test_a_refresh_writes_the_board_only_when_what_it_says_has_changed(endpoint: Endpoint) -> None:
    endpoint.start()
    endpoint.add(token())
    written = endpoint.board.read_bytes()
    endpoint.board.touch()
    stamp = endpoint.board.stat().st_mtime_ns
    time.sleep(1.1)
    code, answer = endpoint.refresh()
    assert (
        code == 200
        and endpoint.board.read_bytes() == written
        and endpoint.board.stat().st_mtime_ns == stamp
        and answer["board"] == json.loads(written)
    )
    (endpoint.stored / "closed").write_text("", encoding="utf-8")
    assert (
        endpoint.refresh()[1]["board"]["closed"] is True
        and json.loads(endpoint.board.read_text(encoding="utf-8"))["closed"] is True
    )
    endpoint.board.write_text("garbage", encoding="utf-8")
    assert (
        endpoint.refresh()[1]["board"]["closed"] is True
        and json.loads(endpoint.board.read_text(encoding="utf-8"))["closed"] is True
    ), "a board that is not one is written again"


def test_two_writers_at_once_are_one_after_the_other(endpoint: Endpoint) -> None:
    endpoint.start(workers=4)
    key = token()
    with ThreadPoolExecutor(8) as pool:
        answers = list(
            pool.map(lambda n: endpoint.add(key, **{"from": at((n + 1) * HOUR), "to": at((n + 2) * HOUR)}), range(8))
        )
    codes = sorted(code for code, _ in answers)
    assert codes == [200] * 5 + [409] * 3, "the limit holds when the adds meet"
    ids = {str(answer["id"]) for code, answer in answers if code == 200}
    assert len(ids) == 5 and {f"{i}.json" for i in ids} == set(endpoint.files())
    assert {row["id"] for row in endpoint.served()["skeds"]} == ids, "the last board written has every sked"
    assert not list(endpoint.site.rglob("*.part"))


def test_the_note_is_one_line_without_control_or_invisible_characters_and_cut_to_80(endpoint: Endpoint) -> None:
    endpoint.start()
    note = (
        "Mercury,\u200b 10\u00a0W\r\nline two\t\x00\x07\x1b[31m red \u202eevil\u202c \u2066x\u2069 \ufeffq\U0001f4fb \u00e4\u3042 "
        + "y" * 200
    )
    code, answer = endpoint.add(token(), note=note)
    kept = answer["board"]["skeds"][0]["note"]
    assert (
        code == 200 and kept.startswith("Mercury, 10 W line two [31m red evil x q \u00e4\u3042 y") and len(kept) == 80
    )
    assert not re.search(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\n\r\t]", kept)
    assert [
        row["note"]
        for row in endpoint.add(token(), call="OH2XYZ", note="   ")[1]["board"]["skeds"]
        if row["call"] == "OH2XYZ"
    ] == [""]


def test_markup_in_the_note_stays_text_in_json(endpoint: Endpoint) -> None:
    endpoint.start()
    endpoint.add(token(), note="<script>alert(1)</script> & co")
    raw = endpoint.board.read_text(encoding="utf-8")
    assert (
        "<" not in raw and ">" not in raw and endpoint.served()["skeds"][0]["note"] == "<script>alert(1)</script> & co"
    )


def test_a_body_over_2048_bytes_is_refused_before_it_is_parsed(endpoint: Endpoint) -> None:
    endpoint.start()
    assert endpoint.add(token(), note="x" * 3000) == (413, {"ok": False, "reason": "too_large"})
    assert endpoint.files() == [] and endpoint.counted() == 0, "refused before it is counted or kept"
    assert endpoint.add(token(), note="x" * 1500)[0] == 200


def test_a_body_without_its_length_is_read_only_to_the_limit(endpoint: Endpoint) -> None:
    endpoint.start()
    body = json.dumps({"action": "refresh", "pad": "x" * 4000}).encode()
    chunked = b"".join(b"%x\r\n%s\r\n" % (len(part), part) for part in (body[:1000], body[1000:])) + b"0\r\n\r\n"
    with socket.create_connection(("127.0.0.1", endpoint.port), timeout=10) as s:
        s.sendall(
            b"POST /api/v1/skeds.php HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\nTransfer-Encoding: chunked\r\nConnection: close\r\n\r\n"
            + chunked
        )
        reply = b""
        while chunk := s.recv(4096):
            reply += chunk
    assert reply.startswith(b"HTTP/1.1 413") and b'{"ok":false,"reason":"too_large"}' in reply


@pytest.mark.parametrize(
    "kind",
    ["text/plain", "application/x-www-form-urlencoded", "multipart/form-data; boundary=x", "application/jsonx", ""],
)
def test_a_body_that_is_not_json_by_its_type_is_refused(endpoint: Endpoint, kind: str) -> None:
    endpoint.start()
    assert endpoint.post({"action": "refresh"}, kind=kind) == (415, {"ok": False, "reason": "bad_request"})
    assert endpoint.post({"action": "refresh"}, kind="application/json; charset=utf-8")[0] == 200


@pytest.mark.parametrize(
    "sked",
    [
        "../../skeds",
        "../salt",
        "aaaaaaaaaaaa/../../x",
        "aaaaaaaaaaaa.json",
        "AAAAAAAAAAAA",
        "/etc/passwd",
        "aaaaaaaaaaa\u0000",
        "rate",
        123456789012,
        None,
        ["aaaaaaaaaaaa"],
    ],
)
def test_a_path_in_an_id_is_a_bad_request_and_touches_nothing(endpoint: Endpoint, sked: object) -> None:
    endpoint.start()
    key = token()
    endpoint.add(key)
    before = {p: p.read_bytes() for p in endpoint.site.rglob("*") if p.is_file() and p.name != "rate.json"}
    assert endpoint.remove(key, sked) == (400, {"ok": False, "reason": "bad_request"})
    assert {p: p.read_bytes() for p in endpoint.site.rglob("*") if p.is_file() and p.name != "rate.json"} == before


def test_only_a_post_is_answered(endpoint: Endpoint) -> None:
    endpoint.start()
    for method in ("GET", "PUT", "DELETE"):
        assert endpoint.post({"action": "refresh"}, method=method) == (405, {"ok": False, "reason": "method"}), method
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(endpoint.url, timeout=10)
    assert e.value.code == 405 and e.value.headers["Allow"] == "POST"
    assert not endpoint.board.exists(), "nothing is written for a refusal"


def test_the_board_and_the_stored_skeds_are_where_the_site_wants_them() -> None:
    for name in ("skeds.json", "skeds-past.json"):
        assert not (ROOT / "site" / name).exists(), "a board in site/ would be uploaded over the live one"
        assert f"Disallow: /{name}" in (ROOT / "site" / "robots.txt").read_text(encoding="utf-8").splitlines()
    deploy = (ROOT / "server" / "deploy.sh").read_text(encoding="utf-8")
    assert "for board in skeds.json skeds-past.json chat.json; do" in deploy
    site = (ROOT / "server" / "neo" / ".htaccess").read_text(encoding="utf-8")
    assert (
        r"RewriteRule ^private(/|$) - [F,L]" in site
        and "api/v1/skeds.php" in site
        and r'<FilesMatch "\.part$">' in site
    )
    endpoint = (ROOT / "server" / "neo" / "api" / "v1" / "skeds.php").read_text(encoding="utf-8")
    assert all(f"SITE_ROOT . '/{name}'" in endpoint for name in ("skeds.json", "skeds-past.json", "private/skeds"))


def test_the_moderation_script_refuses_what_is_no_id_or_call_before_it_asks_for_any_login(tmp_path: Path) -> None:
    script = ROOT / "server" / "skeds.sh"
    environment = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "NEOAPRS_SERVER_SETTINGS": str(tmp_path / "none")}
    shown = subprocess.run([str(script), "--help"], env=environment, capture_output=True, text=True, timeout=30)
    assert (
        shown.returncode == 0
        and "--list" in shown.stdout
        and "rm" in shown.stdout
        and "close" in shown.stdout
        and "block" in shown.stdout
    )
    for args in (
        ["rm", "../salt"],
        ["rm"],
        ["rm", "--since", "yesterday"],
        ["block", "OH2GBA; rm -rf /"],
        ["block"],
        ["unblock", "x y"],
        ["remove"],
        [],
    ):
        done = subprocess.run([str(script), *args], env=environment, capture_output=True, text=True, timeout=30)
        assert done.returncode == 2, (args, done.stdout, done.stderr)
    done = subprocess.run(
        [str(script), "rm", "0123456789ab"], env=environment, capture_output=True, text=True, timeout=30
    )
    assert done.returncode == 1 and "no settings file" in done.stderr, "a good id goes on to the login"


def vectors() -> dict[str, list[dict[str, Any]]]:
    """The conformance vectors of the sked rules, made by the daemon and held by the page."""
    loaded: dict[str, list[dict[str, Any]]] = json.loads(
        (ROOT / "ui" / "src" / "protocol" / "vectors.json").read_text(encoding="utf-8")
    )
    return loaded


def alone(endpoint: Endpoint, **over: object) -> tuple[int, dict[str, Any]]:
    """An add on a board with nothing on it and an address that has asked nothing, so that no limit is met."""
    for kept in endpoint.stored.glob("*.json"):
        kept.unlink()
    return endpoint.add(token(), **over)


def test_the_calls_the_daemon_posts_are_the_calls_the_server_takes(endpoint: Endpoint) -> None:
    endpoint.start()
    for case in vectors()["sked_calls"]:
        code, answer = alone(endpoint, call=case["input"])
        if case["call"]:
            assert code == 200 and answer["board"]["skeds"][0]["call"] == case["call"], case
        else:
            assert code == 400, case


def test_the_dials_and_the_times_the_daemon_takes_are_the_ones_the_server_takes(endpoint: Endpoint) -> None:
    endpoint.start()
    for case in vectors()["sked_dials"]:
        assert alone(endpoint, dial=case["input"])[0] == (200 if case["ok"] else 400), case
    for case in vectors()["sked_times"]:
        # a well formed time that is far from now is refused for that (422), never as a bad request
        code = alone(endpoint, **{"from": case["input"], "to": "2999-01-01T00:00:00Z"})[0]
        assert code == (422 if case["ok"] else 400), case


def test_the_note_the_daemon_makes_is_the_note_the_server_makes(endpoint: Endpoint) -> None:
    endpoint.start()
    for case in vectors()["sked_notes"]:
        code, answer = alone(endpoint, note=case["input"])
        assert code == 200 and answer["board"]["skeds"][0]["note"] == case["note"], case


@pytest.mark.parametrize("script", ["skeds.php", "chat.php"])
def test_an_endpoint_whose_shared_file_is_not_there_yet_answers_unavailable_and_shows_no_path(
    tmp_path: Path, script: str
) -> None:
    if PHP is None:
        pytest.skip("needs php")
    served = Endpoint(tmp_path / "server")
    served.folder.mkdir()
    try:
        served.start()
        (served.site / "private" / "endpoint.php").unlink()
        shutil.copy(ROOT / "server" / "neo" / "api" / "v1" / script, served.site / "api" / "v1" / script)
        request = urllib.request.Request(
            served.url.replace("skeds.php", script),
            data=json.dumps({"action": "refresh"}).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(request, timeout=30)
        body = refused.value.read()
        assert refused.value.code == 503 and json.loads(body) == {"ok": False, "reason": "storage"}
        assert b"private" not in body and str(served.site).encode() not in body
    finally:
        served.stop()


@pytest.mark.parametrize(
    "installation", [None, "", "0", "0123456789ABCDEF0123456789ABCDEF", "0123456789abcdef0123456789abcde", 5]
)
def test_an_add_without_the_installations_id_is_a_bad_request(endpoint: Endpoint, installation: object) -> None:
    endpoint.start()
    assert endpoint.add(token(), installation=installation) == (400, {"ok": False, "reason": "bad_request"})
    assert endpoint.files() == []


def test_an_add_is_taken_only_from_an_installation_the_update_check_saw_ten_minutes_ago_as_the_chats_line(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    nowhere = token()
    assert endpoint.add(token(), installation=nowhere) == (403, {"ok": False, "reason": "unknown"})
    fresh = token()
    endpoint.seen(fresh, 540)
    assert endpoint.add(token(), installation=fresh) == (403, {"ok": False, "reason": "young"})
    assert endpoint.files() == [] and not endpoint.board.exists(), "nothing is written for a refusal"
    assert endpoint.counted() == 0, "a refusal before the brake is not counted"
    endpoint.seen(fresh, 601)
    code, answer = endpoint.add(token(), installation=fresh)
    assert code == 200
    stored = (endpoint.stored / f"{answer['id']}.json").read_text(encoding="utf-8")
    assert fresh not in stored and hashlib.sha256(fresh.encode()).hexdigest() not in stored, "only checked, never kept"


def test_a_blocked_installation_cannot_add_whatever_call_it_uses_and_removes_its_own_with_the_token(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    key = token()
    sked = str(endpoint.add(key, call="OH2AAA")[1]["id"])
    blocked = endpoint.site / "private" / "ids" / "blocked.txt"
    blocked.write_text(hashlib.sha256(endpoint.installation.encode()).hexdigest() + "\n")
    assert endpoint.add(token(), call="OH2CCC") == (403, {"ok": False, "reason": "closed"})
    assert endpoint.remove(key, sked)[0] == 200, "a remove needs the token alone"


def test_a_reserved_call_is_posted_only_from_the_installations_it_is_reserved_for(endpoint: Endpoint) -> None:
    endpoint.start()
    owner = endpoint.installation
    other = token()
    endpoint.seen(other, 3600)
    (endpoint.site / "private" / "reserved.json").write_text(
        json.dumps({"OH2GBA": [hashlib.sha256(owner.encode()).hexdigest()]})
    )
    assert endpoint.add(token(), installation=other, call="OH2GBA-5") == (403, {"ok": False, "reason": "closed"})
    assert endpoint.add(token(), call="OH2GBA-5")[0] == 200
    assert endpoint.add(token(), installation=other, call="OH2XYZ")[0] == 200
