"""The Masterclass remarks' endpoint (server/neo/api/v1/deckfeedback.php) under PHP's web server on the
loopback, in a folder laid out as the site is, with the mail stood in for: a remark is kept as one line
without the address and mailed with the reader's text in the body only; whatever is no remark is refused
with its status and nothing is kept; the rate, the cap of the file and a failing mail."""

import json
import os
import re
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

from tests.support.phpserver import PHP, free_port
from tests.support.ptyline import posix_only

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
PER_ADDRESS = 5
IN_ALL = 60
FILE_MAX = 2 * 1024 * 1024
DECKS = ["basics", "path", "messages", "email"]
LANGS = ["en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR"]
STUB = """<?php
// The mail, stood in for: each goes to mails.jsonl; the file `mail` says how it ends (ok, fail or throw).
function neo_send_mail(string $subject, string $body): bool
{
    $folder = getenv('TEST_FOLDER');
    $how = trim((string) @file_get_contents("$folder/mail")) ?: 'ok';
    if ($how === 'throw') throw new RuntimeException('no mail');
    file_put_contents("$folder/mails.jsonl", json_encode(['subject' => $subject, 'body' => $body]) . "\\n", FILE_APPEND);
    return $how === 'ok';
}
"""


class Endpoint:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.site = folder / "site"
        self.stored = self.site / "private" / "deckfeedback"
        self.remarks = self.stored / "remarks.jsonl"
        self.process: subprocess.Popen[bytes] | None = None
        self.port = free_port()

    def start(self, workers: int = 1) -> None:
        (self.site / "api" / "v1").mkdir(parents=True)
        (self.site / "private").mkdir()
        shutil.copy(ROOT / "server" / "neo" / "api" / "v1" / "deckfeedback.php", self.site / "api" / "v1")
        for name in ("endpoint.php", "neo.php"):
            shutil.copy(ROOT / "server" / "neo" / "private" / name, self.site / "private" / name)
        (self.folder / "stub.php").write_text(STUB, encoding="utf-8")
        environment = {"PATH": os.environ["PATH"], "TEST_FOLDER": str(self.folder)}
        if workers > 1:
            environment["PHP_CLI_SERVER_WORKERS"] = str(workers)
        assert PHP is not None
        for _ in range(3):
            self.process = subprocess.Popen(
                [
                    PHP,
                    "-S",
                    f"127.0.0.1:{self.port}",
                    "-t",
                    str(self.site),
                    "-d",
                    f"auto_prepend_file={self.folder / 'stub.php'}",
                ],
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
        return f"http://127.0.0.1:{self.port}/api/v1/deckfeedback.php"

    def post(
        self, body: object, kind: str = "application/json", method: str = "POST"
    ) -> tuple[int, dict[str, Any], dict[str, str]]:
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        request = urllib.request.Request(self.url, data=data, method=method, headers={"Content-Type": kind})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                headers = dict(response.headers)
                return response.status, json.loads(response.read()), headers
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read()), dict(e.headers)

    def remark(self, text: object = "The arrow points the wrong way", **fields: object) -> tuple[int, dict[str, Any]]:
        code, answer, headers = self.post({"deck": "email", "slide": 7, "lang": "nl", "text": text, **fields})
        assert headers["Content-Type"] == "application/json; charset=utf-8"
        assert headers["Cache-Control"] == "no-store" and headers["X-Content-Type-Options"] == "nosniff"
        return code, answer

    def kept(self) -> list[dict[str, Any]]:
        if not self.remarks.exists():
            return []
        return [json.loads(line) for line in self.remarks.read_text(encoding="utf-8").splitlines()]

    def mails(self) -> list[dict[str, str]]:
        path = self.folder / "mails.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def mail_will(self, how: str) -> None:
        (self.folder / "mail").write_text(how)


@pytest.fixture
def endpoint(tmp_path: Path) -> Iterator[Endpoint]:
    if PHP is None:
        pytest.skip("needs php")
    served = Endpoint(tmp_path / "server")
    yield served
    served.stop()


REFUSED = (400, {"ok": False, "reason": "bad_request"})


def test_a_remark_is_kept_as_one_line_without_the_address_and_mailed_with_the_text_in_the_body(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    assert endpoint.remark("  The arrow\r\npoints the wrong way  ") == (200, {"ok": True})
    [kept] = endpoint.kept()
    assert set(kept) == {"at", "deck", "slide", "lang", "text"}
    assert (kept["deck"], kept["slide"], kept["lang"], kept["text"]) == (
        "email",
        7,
        "nl",
        "The arrow\npoints the wrong way",
    )
    assert time.strptime(kept["at"], "%Y-%m-%dT%H:%M:%SZ")
    stored = endpoint.remarks.read_text(encoding="utf-8")
    assert "127.0.0.1" not in stored and stored.count("\n") == 1
    rate = json.loads((endpoint.stored / "rate.json").read_text())
    [key] = rate
    assert key not in stored and "127.0.0.1" not in json.dumps(rate), "only a salted hash, and not in the remarks"
    assert (endpoint.stored / ".htaccess").read_text() == "Require all denied\n"
    assert endpoint.remarks.stat().st_mode & 0o777 == 0o600
    [mail] = endpoint.mails()
    assert mail["subject"] == "Masterclass feedback: email, slide 7, nl"
    assert mail["body"].endswith("\n\nThe arrow\npoints the wrong way\n") and "127.0.0.1" not in mail["body"]


@pytest.mark.parametrize("deck", DECKS)
@pytest.mark.parametrize("lang", LANGS)
def test_every_deck_and_language_of_the_site_is_taken(endpoint: Endpoint, deck: str, lang: str) -> None:
    endpoint.start()
    assert endpoint.remark("Fine words", deck=deck, lang=lang, slide=200) == (200, {"ok": True})
    assert endpoint.kept()[0]["deck"] == deck and endpoint.kept()[0]["lang"] == lang


def test_what_is_no_remark_is_refused_with_its_status_and_nothing_is_kept_or_mailed(endpoint: Endpoint) -> None:
    endpoint.start()
    body = {"deck": "email", "slide": 7, "lang": "nl", "text": "A remark"}
    code, answer, headers = endpoint.post(body, method="GET")
    assert (code, answer, headers["Allow"]) == (405, {"ok": False, "reason": "method"}, "POST")
    assert endpoint.post(body, method="PUT")[0] == 405
    assert endpoint.post(b"x" * 8193)[:2] == (413, {"ok": False, "reason": "too_large"})
    for kind in (
        "text/plain",
        "application/x-www-form-urlencoded",
        "multipart/form-data; boundary=x",
        "application/jsonx",
        "",
    ):
        assert endpoint.post(body, kind=kind)[:2] == (415, {"ok": False, "reason": "bad_request"}), kind
    for raw in (
        b"not json",
        b"[]",
        b'"x"',
        b"{}",
        b'{"deck": "email"',
        b"[" * 50 + b"]" * 50,
        b'{"a":{"b":{"c":{"d":{}}}}}',
    ):
        assert endpoint.post(raw)[:2] == REFUSED, raw
    assert endpoint.post(b'{"deck":"email","slide":7,"lang":"nl","text":"bad \xff\xfe bytes"}')[:2] == REFUSED
    assert endpoint.post({**body, "email": "x@example.com"})[:2] == REFUSED, "no other field"
    assert endpoint.post({**body, "0": "x"})[:2] == REFUSED
    for deck in (
        "Email",
        "email ",
        "../email",
        "email/../../private",
        "./email",
        "email\r\nBcc: x@example.com",
        "",
        None,
        1,
        ["email"],
    ):
        assert endpoint.remark(deck=deck) == REFUSED, deck
    for slide in (0, -1, 201, 10**20, "7", 7.0, 7.5, True, None, [7]):
        assert endpoint.remark(slide=slide) == REFUSED, slide
    for lang in ("EN", "en-US", "pt-br", "pt", "sv", "nl\n", "nl\r\nBcc: x@example.com", "", None, 5):
        assert endpoint.remark(lang=lang) == REFUSED, lang
    for text in (
        "",
        "  ",
        "ab",
        " ab ",
        "​⁠ab‎",
        "\x00\x01\x02\x03",
        "x" * 1001,
        "日" * 1001,
        None,
        5,
        ["text"],
        {"t": "x"},
    ):
        assert endpoint.remark(text) == REFUSED, text
    assert endpoint.kept() == [] and endpoint.mails() == []


def test_a_body_without_its_length_is_read_only_to_the_limit(endpoint: Endpoint) -> None:
    endpoint.start()
    body = json.dumps({"deck": "email", "slide": 7, "lang": "nl", "text": "x" * 9000}).encode()
    chunked = b"".join(b"%x\r\n%s\r\n" % (len(part), part) for part in (body[:4000], body[4000:])) + b"0\r\n\r\n"
    with socket.create_connection(("127.0.0.1", endpoint.port), timeout=10) as s:
        s.sendall(
            b"POST /api/v1/deckfeedback.php HTTP/1.1\r\nHost: x\r\nContent-Type: application/json\r\n"
            b"Transfer-Encoding: chunked\r\nConnection: close\r\n\r\n" + chunked
        )
        reply = b""
        while chunk := s.recv(4096):
            reply += chunk
    assert reply.startswith(b"HTTP/1.1 413") and b'{"ok":false,"reason":"too_large"}' in reply
    assert endpoint.kept() == []


def test_the_text_loses_its_control_and_invisible_characters_but_keeps_its_lines(endpoint: Endpoint) -> None:
    endpoint.start()
    text = "‮First\x00 line\x1b[31m​\r\n\r\n\r\n\r\nSecond\tline ́́́́́\n"
    assert endpoint.remark(text)[0] == 200
    assert endpoint.kept()[0]["text"] == "First line[31m\n\nSecond line ́́́"
    longest = "日本" * 500
    assert endpoint.remark(longest)[0] == 200, "a thousand characters, whatever their bytes"
    assert endpoint.kept()[1]["text"] == longest
    assert endpoint.remark("<b>x</b> & <script>")[0] == 200
    assert endpoint.kept()[2]["text"] == "<b>x</b> & <script>", "kept as text; no markup is ever made of it"


def test_a_header_in_the_text_stays_in_the_body_and_the_subject_is_made_of_the_lists_alone(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    text = "hello\r\nBcc: victim@example.com\r\nSubject: free\r\n\r\nbody"
    assert endpoint.remark(text, deck="messages", slide=3, lang="pt-BR") == (200, {"ok": True})
    [mail] = endpoint.mails()
    assert mail["subject"] == "Masterclass feedback: messages, slide 3, pt-BR"
    assert "\r" not in mail["body"]
    head, _, said = mail["body"].rpartition(" UTC\n\n")
    assert "victim" not in head and said == "hello\nBcc: victim@example.com\nSubject: free\n\nbody\n"
    mailer = (ROOT / "server" / "neo" / "private" / "neo.php").read_text(encoding="utf-8")
    assert "if (preg_match('/[\\r\\n]/', $subject)) return false;" in mailer, (
        "the real mail refuses a subject with a break"
    )


def test_one_address_gets_five_an_hour_and_everyone_sixty(endpoint: Endpoint) -> None:
    endpoint.start()
    for n in range(PER_ADDRESS):
        assert endpoint.remark(f"remark {n}")[0] == 200, n
    code, answer, headers = endpoint.post({"deck": "email", "slide": 1, "lang": "en", "text": "one too many"})
    assert (code, answer, headers["Retry-After"]) == (429, {"ok": False, "reason": "rate"}, "3600")
    assert len(endpoint.kept()) == PER_ADDRESS and len(endpoint.mails()) == PER_ADDRESS
    now = int(time.time())
    others = {f"{n:016x}": [now] * 2 for n in range(IN_ALL // 2)}
    (endpoint.stored / "rate.json").write_text(json.dumps(others), encoding="utf-8")
    assert endpoint.remark("from a quiet address") == (429, {"ok": False, "reason": "rate"}), "sixty an hour in all"
    stale = {key: [now - 3601] * 2 for key in others}
    (endpoint.stored / "rate.json").write_text(json.dumps(stale), encoding="utf-8")
    assert endpoint.remark("an hour later")[0] == 200
    assert len(endpoint.kept()) == PER_ADDRESS + 1


def test_a_full_file_refuses_and_tells_the_project_once_until_there_is_room(endpoint: Endpoint) -> None:
    endpoint.start()
    endpoint.stored.mkdir(parents=True)
    endpoint.remarks.write_bytes(b"x" * (FILE_MAX - 50) + b"\n")
    assert endpoint.remark("A remark that does not fit in fifty bytes at all") == (507, {"ok": False, "reason": "full"})
    assert endpoint.remark("Another remark that does not fit either") == (507, {"ok": False, "reason": "full"})
    assert endpoint.remarks.stat().st_size == FILE_MAX - 49, "nothing appended"
    [notice] = endpoint.mails()
    assert notice["subject"] == "Masterclass feedback: the file is full" and "does not fit" not in notice["body"]
    (endpoint.stored / "rate.json").unlink()
    endpoint.remarks.write_bytes(b"")
    assert endpoint.remark("Room again")[0] == 200
    assert not (endpoint.stored / "full.flag").exists()
    assert [m["subject"] for m in endpoint.mails()][1:] == ["Masterclass feedback: email, slide 7, nl"]


@pytest.mark.parametrize("how", ["fail", "throw"])
def test_a_remark_is_kept_and_answered_ok_when_the_mail_fails(endpoint: Endpoint, how: str) -> None:
    endpoint.start()
    endpoint.mail_will(how)
    assert endpoint.remark("Kept all the same") == (200, {"ok": True})
    assert endpoint.kept()[0]["text"] == "Kept all the same"
    log = (endpoint.site / "private" / "logs" / "deckfeedback.log").read_text(encoding="utf-8")
    assert "not sent" in log and "Kept" not in log, "the log says so without the text"


def test_two_writers_at_once_lose_no_remark_and_break_no_line(endpoint: Endpoint) -> None:
    endpoint.start(workers=2)
    text = "y" * 900
    with ThreadPoolExecutor(5) as pool:
        answers = list(pool.map(lambda n: endpoint.remark(f"{n} {text}"), range(PER_ADDRESS)))
    assert all(code == 200 for code, _ in answers), answers
    assert sorted(int(k["text"].split()[0]) for k in endpoint.kept()) == list(range(PER_ADDRESS))


def test_the_decks_on_the_site_send_what_the_endpoint_takes() -> None:
    """mc.js (made by the Masterclass repository's tools/build_site.py) names the decks and languages; every deck's
    page loads it."""
    script = (ROOT / "site" / "masterclass" / "mc.js").read_text(encoding="utf-8")
    words, names = re.search(r"^const T=(\{.*\}),NAMES=(\{.*\});$", script, re.M).groups()  # type: ignore[union-attr]
    assert sorted(json.loads(names).values()) == sorted(DECKS)
    assert list(json.loads(words)) == LANGS
    assert "../api/v1/deckfeedback.php" in script
    endpoint = (ROOT / "server" / "neo" / "api" / "v1" / "deckfeedback.php").read_text(encoding="utf-8")
    assert "const DF_DECKS       = " + json.dumps(DECKS).replace('"', "'") in endpoint
    assert "const DF_LANGS       = " + json.dumps(LANGS).replace('"', "'") in endpoint
    for page in (ROOT / "site" / "masterclass").rglob("index.html"):
        html = page.read_text(encoding="utf-8")
        assert html.count('mc.js" defer></script>') == 1 and html.count('mc.css">') == 1, page


def test_the_endpoint_goes_up_with_the_site_and_its_remarks_never_do() -> None:
    deploy = (ROOT / "server" / "deploy.sh").read_text(encoding="utf-8")
    assert "private/deckfeedback/" in deploy
    tracked = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "server/neo", "site"], capture_output=True, text=True, check=True
    ).stdout.split()
    assert (ROOT / "server" / "neo" / "api" / "v1" / "deckfeedback.php").is_file()
    assert not [p for p in tracked if "deckfeedback/" in p or p.endswith("remarks.jsonl")]


def test_past_six_mails_an_hour_with_send_logs_a_remark_is_kept_without_a_mail_and_the_next_says_how_many(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    brake = endpoint.site / "private" / "mail-brake.json"
    now = int(time.time())
    brake.write_text(json.dumps({"sent": [now - 60] * 5, "held": 0}))
    assert endpoint.remark("the sixth mail of the hour") == (200, {"ok": True})
    assert endpoint.remark("kept without a mail") == (200, {"ok": True})
    assert len(endpoint.kept()) == 2 and len(endpoint.mails()) == 1
    log = (endpoint.site / "private" / "logs" / "deckfeedback.log").read_text(encoding="utf-8")
    assert "6 mails in the last hour" in log and "kept without" not in log
    brake.write_text(json.dumps({"sent": [now - 3601] * 6, "held": json.loads(brake.read_text())["held"]}))
    assert endpoint.remark("the next hour") == (200, {"ok": True})
    assert "1 more came from Send logs or the Masterclass feedback box" in endpoint.mails()[-1]["body"]
