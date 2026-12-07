"""The Send logs endpoint of the project's server (server/neo/support/send.php) under PHP's web
server with the mail stubbed: a good bundle is stored and answered with a reference and one mail;
bad input is refused.
"""

import io
import json
import os
import re
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from neoaprs.cli.supportmake import make_bundle
from neoaprs.updatefetch import multipart
from tests.support import oldsupport
from tests.support.clock import FixedClock
from tests.support.ptyline import posix_only
from tests.support.supportdata import fake_folder

pytestmark = posix_only

ROOT = Path(__file__).resolve().parent.parent
PHP = shutil.which("php")
REF = re.compile(r"^NEO-\d{8}-\d{4}-[0-9A-F]{4}$")
STUB = """<?php
// stands in for mail(): the subject and the body, with the headers the real one adds, go to a file
function support_send_mail(string $subject, string $body, string $replyTo = ''): bool
{
    if (getenv('MAIL_FAILS')) return false;
    if (preg_match('/[\\r\\n]/', $subject)) return false;
    $mail = ['subject' => $subject, 'body' => $body, 'headers' => support_mail_headers($replyTo)];
    file_put_contents(getenv('MAIL_OUT'), json_encode($mail) . "\\n", FILE_APPEND);
    return true;
}
"""


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


class Endpoint:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.site = folder / "site"
        self.stored = folder / "private" / "support"
        self.mails = folder / "mails.jsonl"
        self.process: subprocess.Popen[bytes] | None = None
        self.port = free_port()

    def start(self, **env: str) -> None:
        shutil.copytree(ROOT / "server" / "neo" / "support", self.site / "support")
        (self.folder / "stub.php").write_text(STUB, encoding="utf-8")
        environment = {"PATH": os.environ["PATH"], "SUPPORT_DIR": str(self.stored), "MAIL_OUT": str(self.mails), **env}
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
                    "-d",
                    f"upload_tmp_dir={self.folder}",
                    "-d",
                    "upload_max_filesize=22M",
                    "-d",
                    "post_max_size=24M",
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

    def post(
        self,
        fields: dict[str, str] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
        method: str = "POST",
        raw: bytes | None = None,
    ) -> tuple[int, dict[str, object]]:
        kind, body = multipart(fields or {}, files or {})
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/support/send.php",
            data=body if raw is None else raw,
            method=method,
            headers={"Content-Type": kind},
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                assert (
                    response.headers["Content-Type"] == "application/json; charset=utf-8"
                    and response.headers["Cache-Control"] == "no-store"
                )
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def mail_sent(self) -> list[dict[str, str]]:
        return (
            [json.loads(line) for line in self.mails.read_text(encoding="utf-8").splitlines()]
            if self.mails.exists()
            else []
        )


@pytest.fixture
def endpoint(tmp_path: Path) -> Iterator[Endpoint]:
    if PHP is None:
        pytest.skip("needs php")
    served = Endpoint(tmp_path / "server")
    served.folder.mkdir()
    yield served
    served.stop()


@pytest.fixture(scope="module")
def bundle(tmp_path_factory: pytest.TempPathFactory) -> bytes:
    """A real bundle of a fake data folder, as the daemon makes it."""
    base = tmp_path_factory.mktemp("bundle")
    made = make_bundle(fake_folder(base), base / "out", now=FixedClock(), journal=lambda: None)
    return made.path.read_bytes()


def good(bundle: bytes, **over: str) -> dict[str, str]:
    return {"note": "It stopped beaconing.", "call": "OH2GBA", "version": "0.16.1", "platform": "linux", **over}


def zipped(names: list[str]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as z:
        for name in names:
            z.writestr(name, "x")
    return buffer.getvalue()


def test_a_good_bundle_is_stored_with_its_json_answered_with_a_reference_and_mailed_once_without_the_file(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    code, answer = endpoint.post(good(bundle), {"bundle": ("neoaprs-support-OH2GBA.zip", bundle)})
    ref = str(answer["ref"])
    assert code == 200 and answer == {"ok": True, "ref": ref} and REF.match(ref)
    assert (endpoint.stored / f"{ref}.zip").read_bytes() == bundle
    meta = json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))
    assert (
        meta["ref"] == ref
        and meta["call"] == "OH2GBA"
        and meta["version"] == "0.16.1"
        and meta["platform"] == "linux"
        and meta["note"] == "It stopped beaconing."
    )
    assert meta["size"] == len(bundle) and re.match(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$", meta["time"])
    assert sorted(p.name for p in endpoint.stored.iterdir() if p.name.startswith("NEO-")) == [
        f"{ref}.json",
        f"{ref}.zip",
    ], "no half-written file is left"
    (mail,) = endpoint.mail_sent()
    assert mail["subject"] == f"NeoAPRS logs {ref} from OH2GBA"
    for line in (
        f"Reference: {ref}",
        "Call:      OH2GBA",
        "Version:   0.16.1",
        "Platform:  linux",
        f"Size:      {len(bundle) // 1024} KB",
        "It stopped beaconing.",
    ):
        assert line in mail["body"]
    assert "PK" not in mail["body"], "the zip stays on the server"
    assert (endpoint.stored / ".htaccess").read_text(encoding="utf-8") == "Require all denied\n"


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_two_files_have_two_references(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    refs = {str(endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[1]["ref"]) for _ in range(3)}
    assert len(refs) == 3 and len(list(endpoint.stored.glob("NEO-*.zip"))) == 3 and len(endpoint.mail_sent()) == 3


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"just text, no zip",
        b"PK\x03\x04" + b"\x00" * 100,
        b"PK\x03\x04" + b"junk" * 5000 + b"PK\x05\x06" + b"\x00" * 18,
    ],
)
def test_what_is_not_a_zip_is_refused_and_nothing_is_kept_or_mailed(endpoint: Endpoint, content: bytes) -> None:
    endpoint.start()
    code, answer = endpoint.post({"note": "x"}, {"bundle": ("a.zip", content)})
    assert code == 400 and answer["ok"] is False and answer["reason"] in ("not_a_bundle", "bad_request")
    assert not list(endpoint.stored.glob("NEO-*")) and endpoint.mail_sent() == []


@pytest.mark.parametrize(
    "names",
    [
        ["notes.txt"],
        ["summary.txt", "../evil.php"],
        ["summary.txt", "evil.php"],
        ["summary.txt", "logs/../x.txt"],
        ["summary.txt", "/etc/passwd"],
        ["README.txt", "settings.json"],
        ["summary.txt", "logs/a/b.txt"],
    ],
)
def test_a_zip_whose_members_are_not_those_of_a_bundle_is_refused(endpoint: Endpoint, names: list[str]) -> None:
    endpoint.start()
    code, answer = endpoint.post(good(b""), {"bundle": ("a.zip", zipped(names))})
    assert (code, answer) == (400, {"ok": False, "reason": "not_a_bundle"})
    assert not list(endpoint.stored.glob("NEO-*"))


def test_a_zip_that_unpacks_to_more_than_50_megabytes_or_has_more_members_than_a_bundle_can_is_refused(
    endpoint: Endpoint,
) -> None:
    endpoint.start()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("summary.txt", "x")
        z.writestr("logs/neoaprs.log", b"\0" * (60 * 1024 * 1024))
    assert len(buffer.getvalue()) < 100 * 1024
    assert endpoint.post(good(b""), {"bundle": ("a.zip", buffer.getvalue())}) == (
        400,
        {"ok": False, "reason": "not_a_bundle"},
    )
    many = ["summary.txt"] + [f"logs/neoaprs.log.{i}" for i in range(45)]
    assert endpoint.post(good(b""), {"bundle": ("a.zip", zipped(many))}) == (
        400,
        {"ok": False, "reason": "not_a_bundle"},
    )
    assert not list(endpoint.stored.glob("NEO-*"))


def test_the_members_of_every_part_of_a_bundle_are_accepted(endpoint: Endpoint) -> None:
    endpoint.start()
    names = [
        "README.txt",
        "summary.txt",
        "settings.json",
        "state.json",
        "doctor.txt",
        "database.txt",
        "packets.txt",
        "page.json",
        "page-errors.json",
        "logs/neoaprs.log",
        "logs/neoaprs.log.1",
        "logs/neoaprs-app.log",
        "logs/journal.txt",
        "packets.error.txt",
    ]
    assert endpoint.post(good(b""), {"bundle": ("a.zip", zipped(names))})[0] == 200


def test_no_file_and_no_words_is_a_bad_request_and_so_is_a_bundle_that_is_no_file(endpoint: Endpoint) -> None:
    endpoint.start()
    for fields in ({}, {"call": "OH2GBA"}, {"note": ""}, {"note": " \n\t "}, {"note": "\x00\x07"}):
        assert endpoint.post(fields) == (400, {"ok": False, "reason": "bad_request"}), fields
    assert endpoint.post({"bundle": "a text, not a file"}) == (400, {"ok": False, "reason": "bad_request"})
    assert endpoint.post({"note": "words", "bundle": "a text, not a file"}) == (
        400,
        {"ok": False, "reason": "bad_request"},
    ), "a bundle that is no file is not a note alone"
    assert endpoint.post({"note": "words"}, {"logs": ("a.zip", zipped(["summary.txt"]))}) == (
        400,
        {"ok": False, "reason": "bad_request"},
    ), "a file under another name is not a note alone"
    assert endpoint.post({"note": "words"}, {"bundle": ("", b"")})[0] == 400, (
        "a bundle with no file name and nothing in it is not a note alone"
    )
    for kind, body in (
        ("application/x-www-form-urlencoded", b"note=words&call=OH2GBA"),
        ("application/json", b'{"note": "words"}'),
        ("text/plain", b"note=words"),
    ):
        request = urllib.request.Request(
            f"http://127.0.0.1:{endpoint.port}/support/send.php",
            data=body,
            method="POST",
            headers={"Content-Type": kind},
        )
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(request, timeout=30)
        assert refused.value.code == 400 and json.loads(refused.value.read()) == {
            "ok": False,
            "reason": "bad_request",
        }, f"{kind}: a note alone is the program's form, multipart/form-data, and nothing else"
    assert not list(endpoint.stored.glob("NEO-*")) and endpoint.mail_sent() == []


def test_a_note_alone_is_kept_as_a_json_without_a_zip_and_the_mail_says_that_no_file_came(endpoint: Endpoint) -> None:
    endpoint.start()
    code, answer = endpoint.post(
        {"note": "Thanks for the HF mode.", "call": "OH2GBA", "version": "0.20.1", "platform": "win32"}
    )
    ref = str(answer["ref"])
    assert code == 200 and answer == {"ok": True, "ref": ref} and REF.match(ref)
    assert sorted(p.name for p in endpoint.stored.iterdir() if p.name.startswith("NEO-")) == [f"{ref}.json"], (
        "no zip, and no half-written file"
    )
    meta = json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))
    assert meta == {
        "ref": ref,
        "time": meta["time"],
        "call": "OH2GBA",
        "version": "0.20.1",
        "platform": "win32",
        "file": False,
        "size": 0,
        "note": "Thanks for the HF mode.",
        "email": "",
    }
    (mail,) = endpoint.mail_sent()
    assert mail["subject"] == f"NeoAPRS message {ref} from OH2GBA"
    lines = mail["body"].splitlines()
    assert (
        lines[0] == "A NeoAPRS message was sent, without the support file." and lines[-1] == "Thanks for the HF mode."
    )
    assert "Size:" not in mail["body"] and "support-fetch" not in mail["body"] and f"Reference: {ref}" in mail["body"]


def test_an_address_for_a_reply_is_kept_in_the_json_and_named_in_the_mail_with_a_file_and_with_a_note_alone(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    with_file = str(endpoint.post(good(bundle, email="oh2xyz@example.org"), {"bundle": ("a.zip", bundle)})[1]["ref"])
    alone = str(endpoint.post({"note": "Write back.", "email": "oh2xyz@example.org", "call": "OH2XYZ"})[1]["ref"])
    for ref in (with_file, alone):
        assert (
            json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))["email"] == "oh2xyz@example.org"
        )
    mails = endpoint.mail_sent()
    assert all("Email:     oh2xyz@example.org" in m["body"] and "oh2xyz@" not in m["subject"] for m in mails)
    assert all("\r\nReply-To: oh2xyz@example.org\r\n" in m["headers"] for m in mails), "a reply goes to the person"
    assert len(mails) == 2


def test_a_reply_goes_to_nobody_when_the_address_is_none_or_could_not_stand_in_a_header(endpoint: Endpoint) -> None:
    endpoint.start()
    odd = [
        "",
        "two,oh2xyz@example.org",
        "<oh2xyz@example.org>",
        '"x"@example.org;b',
        "ö@example.org",
        "oh2xyz@localhost",
    ]
    for address in odd:
        (endpoint.stored / "rate.json").unlink(missing_ok=True)
        assert endpoint.post({"note": "x", "email": address})[0] == 200, address
    mails = endpoint.mail_sent()
    assert len(mails) == len(odd)
    for m in mails:
        assert "Reply-To" not in m["headers"], m["headers"]
        assert m["headers"].startswith("From: NeoAPRS <noreply@oh2gba.eu>\r\n") and m["headers"].count("\r\n") == 3


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_form_without_an_address_is_taken_as_before_and_one_that_is_not_an_address_is_kept_empty(
    endpoint: Endpoint, bundle: bytes
) -> None:
    """An older copy sends no email field; the rule is the daemon's (the vectors of the page)."""
    endpoint.start()
    ref = str(endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[1]["ref"])
    assert json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))["email"] == ""
    assert "Email:     -" in endpoint.mail_sent()[0]["body"]
    for given in oldsupport.REPLY_ADDRESSES:
        ok = oldsupport.reply_address(given) != ""
        try:
            given.encode("utf-8")
        except UnicodeEncodeError:
            continue  # a lone surrogate cannot be posted at all
        (endpoint.stored / "rate.json").unlink()
        code, answer = endpoint.post({"note": "x", "email": given})
        assert code == 200, (given, answer)
        meta = json.loads((endpoint.stored / f"{answer['ref']}.json").read_text(encoding="utf-8"))
        assert meta["email"] == (given if ok else ""), given


def test_the_server_keeps_of_a_note_what_the_daemon_and_the_page_say_it_keeps(endpoint: Endpoint) -> None:
    """The cleaning of the versions that send here (support_note): what send.php stores, or its refusal of an empty one."""
    endpoint.start()
    cases = [{"input": t, "note": oldsupport.support_note(t)} for t in oldsupport.SUPPORT_NOTES]
    for case in cases:
        (endpoint.stored / "rate.json").unlink(missing_ok=True)
        code, answer = endpoint.post({"note": case["input"]})
        if case["note"] == "":
            assert code == 400, case
            continue
        assert code == 200, (case, answer)
        kept = json.loads((endpoint.stored / f"{answer['ref']}.json").read_text(encoding="utf-8"))
        assert kept["note"] == case["note"], case


def test_a_bundle_says_in_its_json_that_a_file_came(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    ref = str(endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[1]["ref"])
    assert json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))["file"] is True
    assert endpoint.mail_sent()[0]["body"].splitlines()[0] == "A NeoAPRS support file was sent."


def test_a_note_alone_is_cleaned_and_cut_as_one_with_a_file_and_cannot_reach_the_subject(endpoint: Endpoint) -> None:
    endpoint.start()
    code, answer = endpoint.post(
        {"note": "Subject: hijack\r\nBcc: evil@example.org\x00\n" + "y" * 3000, "call": "OH2GBA\r\nBcc: x@y.z"}
    )
    assert code == 200
    kept = json.loads((endpoint.stored / f"{answer['ref']}.json").read_text(encoding="utf-8"))
    assert (
        len(kept["note"]) == 2000
        and kept["note"].startswith("Subject: hijack\nBcc: evil@example.org\n")
        and kept["call"] == "OH2GBABccxyz"
    )
    (mail,) = endpoint.mail_sent()
    assert mail["subject"] == f"NeoAPRS message {answer['ref']} from OH2GBABccxyz" and "hijack" not in mail["subject"]


def test_notes_alone_use_the_senders_share_with_the_files_and_the_refused_ones_only_their_own(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    codes = [endpoint.post({"note": "words"})[0]] + [
        endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] for _ in range(4)
    ]
    assert codes == [200] * 5
    assert (
        endpoint.post({"note": "one more"}) == (429, {"ok": False, "reason": "rate"})
        and endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 429
    )
    rates = json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8"))
    assert [len(times) for times in rates["stored"].values()] == [5] and not rates["bad"]
    assert [len(times) for times in rates["notes"].values()] == [1]
    assert (
        len(list(endpoint.stored.glob("NEO-*.json"))) == 5
        and len(list(endpoint.stored.glob("NEO-*.zip"))) == 4
        and len(endpoint.mail_sent()) == 5
    )


def test_one_note_alone_an_hour_from_an_address_five_in_all_and_fifty_in_the_folder(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    assert endpoint.post({"note": "first"})[0] == 200
    assert endpoint.post({"note": "second"}) == (429, {"ok": False, "reason": "rate"})
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200, "a file still goes"
    path = endpoint.stored / "rate.json"
    now = int(time.time())
    held = json.loads(path.read_text(encoding="utf-8"))
    held["notes"] = {f"{i:016x}": [now] for i in range(5)}
    path.write_text(json.dumps(held), encoding="utf-8")
    endpoint.stored.joinpath("salt").write_text("another address now", encoding="utf-8")
    assert endpoint.post({"note": "a sixth sender"}) == (429, {"ok": False, "reason": "rate"})
    held["notes"] = {}
    path.write_text(json.dumps(held), encoding="utf-8")
    for n in range(49):
        (endpoint.stored / f"NEO-20200101-0000-{n:04X}.json").write_text("{}", encoding="utf-8")
    assert endpoint.post({"note": "the folder has room for notes no more"}) == (429, {"ok": False, "reason": "rate"})
    assert "the notes alone hold their 50 references" in (endpoint.stored.parent / "logs" / "support.log").read_text()
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200, "a bundle is not kept out by notes"


def test_past_six_mails_an_hour_a_post_is_kept_without_a_mail_and_the_next_mail_says_how_many(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    now = int(time.time())
    brake = endpoint.stored.parent / "mail-brake.json"
    brake.parent.mkdir(parents=True, exist_ok=True)
    brake.write_text(json.dumps({"sent": [now - 60] * 6, "held": 2}))
    code, answer = endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})
    assert code == 200 and (endpoint.stored / f"{answer['ref']}.json").exists() and endpoint.mail_sent() == []
    assert "6 mails in the last hour" in (endpoint.stored.parent / "logs" / "support.log").read_text()
    brake.write_text(json.dumps({"sent": [now - 3601] * 6, "held": 3}))
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200
    [mail] = endpoint.mail_sent()
    assert "3 more came from Send logs or the Masterclass feedback box without a mail of their own" in mail["body"]
    assert json.loads(brake.read_text())["held"] == 0


def test_a_full_folder_refuses_a_note_alone_too_and_notes_fill_it_as_files_do(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    fill(endpoint, 299)
    assert endpoint.post({"note": "the 300th"})[0] == 200
    assert endpoint.post({"note": "one too many"}) == (429, {"ok": False, "reason": "rate"})
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)}) == (429, {"ok": False, "reason": "rate"}), (
        "the notes count: 299 bundles and a note are a full folder"
    )
    log = (endpoint.stored.parent / "logs" / "support.log").read_text(encoding="utf-8")
    assert (
        "the folder is full (300 kept" in log
        and "a note was refused" in log
        and "a file was refused" in log
        and "one too many" not in log
    )
    assert [m["subject"] for m in endpoint.mail_sent()][1:] == ["NeoAPRS logs: the folder is full"]


def test_a_note_alone_that_is_older_than_30_days_is_removed_as_a_file_is(endpoint: Endpoint) -> None:
    endpoint.start()
    ref = str(endpoint.post({"note": "old words"})[1]["ref"])
    stamp = time.time() - 31 * 86400
    os.utime(endpoint.stored / f"{ref}.json", (stamp, stamp))
    (endpoint.stored / "rate.json").unlink()
    new = str(endpoint.post({"note": "new words"})[1]["ref"])
    assert sorted(p.name for p in endpoint.stored.glob("NEO-*")) == [f"{new}.json"]


def test_only_a_post_is_answered(endpoint: Endpoint) -> None:
    endpoint.start()
    for method in ("GET", "PUT", "DELETE"):
        assert endpoint.post(method=method, raw=b"x") == (405, {"ok": False, "reason": "method"}), method
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(f"http://127.0.0.1:{endpoint.port}/support/send.php", timeout=10)
    assert e.value.code == 405 and e.value.headers["Allow"] == "POST"


def test_a_body_over_10_megabytes_is_refused_before_it_is_read_and_one_under_it_is_taken(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    big = zipped(["summary.txt"]) + b"\x00" * (11 * 1024 * 1024)
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", big)}) == (413, {"ok": False, "reason": "too_large"})
    assert not list(endpoint.stored.glob("NEO-*")) and endpoint.mail_sent() == []
    # A zip with a long tail before its end record is the end record's business, not the size's
    fits = zipped(["summary.txt"]) + b"\x00" * (9 * 1024 * 1024)
    code, answer = endpoint.post(good(bundle), {"bundle": ("a.zip", fits)})
    assert code in (200, 400), "not refused for its size"
    assert answer.get("reason") != "too_large"


def test_a_file_over_10_megabytes_in_a_body_that_fits_is_too_large_too(endpoint: Endpoint, bundle: bytes) -> None:
    """The file's own limit is the program's, not PHP's: a body of 10 MB and a bit that the settings
    would take."""
    endpoint.start()
    over = zipped(["summary.txt"]) + b"\x00" * (10 * 1024 * 1024 - 100)
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", over)}) == (413, {"ok": False, "reason": "too_large"})
    assert not list(endpoint.stored.glob("NEO-*"))


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_a_sender_is_held_to_five_files_an_hour_and_the_hash_of_the_address_is_all_that_is_kept(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    answers = [endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)}) for _ in range(7)]
    assert [code for code, _ in answers] == [200] * 5 + [429] * 2 and answers[5][1] == {"ok": False, "reason": "rate"}
    assert len(list(endpoint.stored.glob("NEO-*.zip"))) == 5 and len(endpoint.mail_sent()) == 5
    kept = "".join(p.read_text(encoding="utf-8", errors="replace") for p in endpoint.stored.iterdir() if p.is_file())
    assert "127.0.0.1" not in kept, "the address is written nowhere"
    rates = json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8"))
    assert (
        len(rates["stored"]) == 1
        and all(re.fullmatch(r"[0-9a-f]{16}", key) for key in rates["stored"])
        and not rates["bad"]
    )


def test_the_hour_gives_the_share_back(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    for _ in range(5):
        assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 429
    path = endpoint.stored / "rate.json"
    old = int(time.time()) - 3700
    path.write_text(
        json.dumps(
            {"stored": {key: [old] * 5 for key in json.loads(path.read_text(encoding="utf-8"))["stored"]}, "bad": {}}
        ),
        encoding="utf-8",
    )
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200


def test_the_call_the_version_and_the_platform_are_cleaned_and_cannot_make_a_header_or_a_name(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    code, answer = endpoint.post(
        good(
            bundle,
            call="OH2GBA\r\nBcc: evil@example.org\r\nSubject: x",
            version="1.0\r\nBcc: a@b.c" + "9" * 40,
            platform="linux/../../etc/passwd\nTo: x",
        ),
        {"bundle": ("../../evil.php", bundle)},
    )
    ref = str(answer["ref"])
    assert code == 200
    meta = json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))
    assert meta["call"] == "OH2GBABccevi"
    assert re.fullmatch(r"[0-9A-Za-z._+-]{0,20}", meta["version"]) and len(meta["version"]) == 20
    assert re.fullmatch(r"[0-9A-Za-z._-]{0,40}", meta["platform"])
    (mail,) = endpoint.mail_sent()
    assert (
        "\n" not in mail["subject"]
        and "\r" not in mail["subject"]
        and mail["subject"] == f"NeoAPRS logs {ref} from {meta['call']}"
    )
    assert sorted(p.name for p in endpoint.stored.rglob("*") if p.is_file() and p.name.startswith("NEO-")) == [
        f"{ref}.json",
        f"{ref}.zip",
    ]
    assert not list(endpoint.folder.rglob("evil.php"))
    assert endpoint.post(good(bundle, call="\r\n!!"), {"bundle": ("a.zip", bundle)})[0] == 200
    assert re.fullmatch(r"NeoAPRS logs NEO-\d{8}-\d{4}-[0-9A-F]{4}", endpoint.mail_sent()[-1]["subject"]), (
        "no call is no 'from'"
    )


@pytest.mark.slow("makes a support bundle from a daemon and its database")
def test_the_note_is_text_cut_to_2000_characters_and_stays_in_the_body_of_the_mail(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    note = (
        "Subject: hijack\r\nBcc: evil@example.org\r\n\r\nline two \u00e4\u3042\U0001f4fb\x00\x07\x1b[31m red\n"
        + "y" * 3000
    )
    code, answer = endpoint.post(good(bundle, note=note), {"bundle": ("a.zip", bundle)})
    assert code == 200
    kept = json.loads((endpoint.stored / f"{answer['ref']}.json").read_text(encoding="utf-8"))["note"]
    assert (
        len(kept) == 2000
        and kept.startswith("Subject: hijack\nBcc: evil@example.org\n\nline two \u00e4\u3042\U0001f4fb[31m red\n")
        and not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", kept)
    )
    (mail,) = endpoint.mail_sent()
    assert (
        mail["subject"].startswith("NeoAPRS logs NEO-")
        and "hijack" not in mail["subject"]
        and "evil" not in mail["subject"]
    )
    assert kept in mail["body"]


def test_a_note_that_is_not_utf8_keeps_its_ascii_and_a_missing_one_is_empty(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    boundary = "xxboundaryxx"
    body = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="note"\r\n\r\n'.encode()
        + b"plain \xff\xfe text\r\n"
        + f'--{boundary}\r\nContent-Disposition: form-data; name="bundle"; filename="a.zip"\r\n\r\n'.encode()
        + bundle
        + f"\r\n--{boundary}--\r\n".encode()
    )
    request = urllib.request.Request(
        f"http://127.0.0.1:{endpoint.port}/support/send.php",
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        ref = json.loads(response.read())["ref"]
    assert json.loads((endpoint.stored / f"{ref}.json").read_text(encoding="utf-8"))["note"] == "plain  text"
    ref2 = str(endpoint.post({"call": "OH2GBA"}, {"bundle": ("a.zip", bundle)})[1]["ref"])
    assert json.loads((endpoint.stored / f"{ref2}.json").read_text(encoding="utf-8"))["note"] == ""
    assert "(none)" in endpoint.mail_sent()[-1]["body"]


def test_a_failed_mail_is_logged_and_the_upload_still_succeeds(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start(MAIL_FAILS="1")
    code, answer = endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})
    assert code == 200 and answer["ok"] is True and (endpoint.stored / f"{answer['ref']}.zip").is_file()
    assert endpoint.mail_sent() == []
    line = (endpoint.stored.parent / "logs" / "support.log").read_text(encoding="utf-8")
    assert f"the mail for {answer['ref']} was not sent" in line and "127.0.0.1" not in line and "stopped" not in line


def test_the_files_are_kept_where_the_web_is_refused_them(endpoint: Endpoint) -> None:
    deny = "Require all denied"
    assert deny in (ROOT / "server" / "neo" / "private" / ".htaccess").read_text(encoding="utf-8")
    site = (ROOT / "server" / "neo" / ".htaccess").read_text(encoding="utf-8")
    assert r"RewriteRule ^private(/|$) - [F,L]" in site and r'<FilesMatch "^\.user\.ini$">' in site
    ini = (ROOT / "server" / "neo" / "support" / ".user.ini").read_text(encoding="utf-8")
    assert "upload_max_filesize = 10M" in ini and "post_max_size = 11M" in ini
    default = "private/support"
    assert default in (ROOT / "server" / "neo" / "support" / "send.php").read_text(encoding="utf-8")


def fill(endpoint: Endpoint, count: int, size: int = 10, age_days: float = 0.0) -> list[str]:
    """Stored files as the endpoint leaves them (a zip and its json of `size` bytes), `age_days`
    old; their references."""
    endpoint.stored.mkdir(parents=True, exist_ok=True)
    refs = []
    for i in range(count):
        ref = f"NEO-20200101-{i // 65536:04d}-{i % 65536:04X}"
        for suffix in (".zip", ".json"):
            path = endpoint.stored / f"{ref}{suffix}"
            path.write_bytes(b"x" * size)
            old = time.time() - age_days * 86400
            os.utime(path, (old, old))
        refs.append(ref)
    return refs


def test_requests_that_store_nothing_do_not_use_up_the_share_of_everyone(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    for _ in range(80):
        # No file and no words: refused, and counted against this address alone
        endpoint.post({"call": "OH2GBA"})
    answers = [endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)}) for _ in range(2)]
    assert answers[0] == (429, {"ok": False, "reason": "rate"}), "this address has used its refusals"
    rates = json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8"))
    assert not rates["stored"] and len(rates["bad"]) == 1 and len(next(iter(rates["bad"].values()))) == 20, (
        "the refusals are kept for the one address, at the limit"
    )
    # another address (the hashes are of the address: a second one is made by writing another key's
    # worth of stored files in the whole)
    path = endpoint.stored / "rate.json"
    path.write_text(json.dumps({"stored": {}, "bad": {}}), encoding="utf-8")
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200, (
        "the whole share was never touched by the refusals"
    )


def test_the_share_of_all_senders_is_counted_in_stored_files_only(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200
    path = endpoint.stored / "rate.json"
    now = int(time.time())
    held = json.loads(path.read_text(encoding="utf-8"))
    # 19 other senders have stored a file this hour, 20 in all with this one
    held["stored"].update({f"{i:016x}": [now] for i in range(19)})
    held["bad"] = {f"{i:016x}": [now] * 20 for i in range(500)}  # and 500 others are refused over and over
    path.write_text(json.dumps(held), encoding="utf-8")
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)}) == (429, {"ok": False, "reason": "rate"})
    held["stored"].pop(f"{18:016x}")
    path.write_text(json.dumps(held), encoding="utf-8")
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200, (
        "one place is free again, and the refusals of others did not take it"
    )


def test_an_address_that_is_refused_twenty_times_an_hour_is_answered_rate_and_has_the_hour_to_wait(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    codes = [endpoint.post({"note": "x"}, {"bundle": ("a.zip", b"no zip")})[0] for _ in range(22)]
    assert codes == [400] * 20 + [429] * 2
    request = urllib.request.Request(
        f"http://127.0.0.1:{endpoint.port}/support/send.php",
        data=b"x",
        method="POST",
        headers={"Content-Type": "multipart/form-data; boundary=x"},
    )
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(request, timeout=10)
    assert e.value.code == 429 and e.value.headers["Retry-After"] == "3600"
    assert not list(endpoint.stored.glob("NEO-*")) and endpoint.mail_sent() == []


def test_files_older_than_30_days_are_removed_at_an_accepted_upload_and_newer_ones_stay(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    old = fill(endpoint, 3, age_days=31)
    young = "NEO-20200101-9999-AAAA"
    for suffix in (".zip", ".json"):
        (endpoint.stored / f"{young}{suffix}").write_bytes(b"x")
        stamp = time.time() - 29 * 86400
        os.utime(endpoint.stored / f"{young}{suffix}", (stamp, stamp))
    other = endpoint.stored / "notes.txt"
    other.write_text("not ours", encoding="utf-8")
    os.utime(other, (time.time() - 90 * 86400,) * 2)
    refused = endpoint.post({"note": "x"}, {"bundle": ("a.zip", b"no zip")})[0]
    assert refused == 400 and all((endpoint.stored / f"{r}.zip").exists() for r in old), (
        "a refused request removes nothing"
    )
    code, answer = endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})
    assert code == 200
    left = sorted(p.name for p in endpoint.stored.glob("NEO-*"))
    assert left == sorted([f"{young}.zip", f"{young}.json", f"{answer['ref']}.zip", f"{answer['ref']}.json"])
    assert other.exists() and (endpoint.stored / "salt").exists() and (endpoint.stored / "rate.json").exists()


def test_a_full_folder_refuses_with_a_reason_the_program_knows_and_says_why_in_its_log(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    fill(endpoint, 300)
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)}) == (429, {"ok": False, "reason": "rate"})
    assert len(list(endpoint.stored.glob("NEO-*.zip"))) == 300 and [m["subject"] for m in endpoint.mail_sent()] == [
        "NeoAPRS logs: the folder is full"
    ], "no file was mailed, only that the folder is full"
    assert "the folder is full (300 kept" in (endpoint.stored.parent / "logs" / "support.log").read_text(
        encoding="utf-8"
    )
    rates = json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8") or "{}")
    assert not rates.get("stored"), "a refusal for a full folder does not use the sender's share"
    (endpoint.stored / "NEO-20200101-0000-0000.zip").unlink()
    (endpoint.stored / "NEO-20200101-0000-0000.json").unlink()
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200


def test_a_folder_that_would_pass_its_size_refuses_the_file_that_makes_it_so(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start()
    fill(endpoint, 19, size=int(5.2 * 1024 * 1024))  # 19 zips and 19 jsons of 5.2 MB: 197.6 MB
    assert len(bundle) < 1024 * 1024
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200, "under the 200 MB with this file"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_STORED) as z:
        z.writestr("summary.txt", os.urandom(9 * 1024 * 1024))
    big = buffer.getvalue()  # a whole bundle of 9 MB: over the 200 MB
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", big)}) == (429, {"ok": False, "reason": "rate"}), "over it"


def test_the_reasons_of_every_refusal_are_those_the_program_has_words_for() -> None:
    """The daemon keeps `rate` and `too_large` and calls anything else `refused`
    (tests/support/oldsupport.py, as the versions that send here did): the endpoint names no other
    reason than the ones those versions show, and no new one."""
    REASONS = oldsupport.REASONS

    source = (ROOT / "server" / "neo" / "support" / "send.php").read_text(encoding="utf-8")
    named = set(re.findall(r"support_refuse\(\d+, '([a-z_]+)'", source)) | set(
        re.findall(r"\[\d+, '([a-z_]+)'\]", source)
    )
    assert named == {"method", "rate", "too_large", "bad_request", "not_a_bundle", "storage"}
    assert set(REASONS) <= named


def test_the_project_is_mailed_once_when_the_folder_first_has_no_room_and_again_after_a_file_was_stored(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    refs = fill(endpoint, 300)
    for _ in range(3):
        assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 429
    mails = endpoint.mail_sent()
    assert len(mails) == 1 and "full" in mails[0]["subject"], "told once, not at each refusal"
    for ref in refs[:2]:
        (endpoint.stored / f"{ref}.zip").unlink()
        (endpoint.stored / f"{ref}.json").unlink()
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 200
    mails = endpoint.mail_sent()
    assert len(mails) == 2 and "full" not in mails[1]["subject"], "the mail of the stored file; the flag is gone"
    fill(endpoint, 300 - len(list(endpoint.stored.glob("NEO-*.zip"))))
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 429
    assert sum("full" in m["subject"] for m in endpoint.mail_sent()) == 2, "full again, told again"


def test_uploads_at_the_same_moment_do_not_pass_the_cap_together(endpoint: Endpoint, bundle: bytes) -> None:
    endpoint.start(PHP_CLI_SERVER_WORKERS="8")
    # A folder to read takes time: the uploads are all at their count while the first is not yet
    # stored
    fill(endpoint, 280)
    # Room for one file (a zip and its json of some 300 bytes), not for two
    room = len(bundle) + 400
    filler = endpoint.stored / "NEO-20200101-9999-0000.json"
    filler.write_bytes(b"x" * (200 * 1024 * 1024 - room - 280 * 20))
    with ThreadPoolExecutor(5) as pool:
        codes = sorted(pool.map(lambda _: endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0], range(5)))
    assert codes == [200, 429, 429, 429, 429]
    assert len(list(endpoint.stored.glob("NEO-2*-*.zip"))) == 281


def test_the_times_of_an_hour_ago_are_dropped_from_the_file_also_when_the_request_is_refused_for_a_full_folder(
    endpoint: Endpoint, bundle: bytes
) -> None:
    endpoint.start()
    fill(endpoint, 300)
    old = int(time.time()) - 2 * 3600
    (endpoint.stored / "rate.json").write_text(
        json.dumps({"stored": {"aaaaaaaaaaaaaaaa": [old]}, "bad": {"bbbbbbbbbbbbbbbb": [old]}}), encoding="utf-8"
    )
    assert endpoint.post(good(bundle), {"bundle": ("a.zip", bundle)})[0] == 429
    assert json.loads((endpoint.stored / "rate.json").read_text(encoding="utf-8")) == {
        "stored": [],
        "bad": [],
        "notes": [],
    }
