"""No user name and no computer name (neoaprs/personal.py): the home folder becomes `~` in the shapes of Windows, macOS
and Linux, the account's name in a path and the computer's name are hidden, in the daemon's log as it is written and
in every member of the support bundle, also in logs an older version wrote."""

import logging
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

from neoaprs import daemon, personal
from neoaprs.cli.supportbundle import Member, write_zip
from neoaprs.personal import Personal

WHEN = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("home", "said", "shown"),
    [
        ("/home/kalle", "NeoAPRS 0.44.0 starting, data in /home/kalle/.local/share/neoaprs", "data in ~/.local/share"),
        ("/Users/kalle", "data in /Users/kalle/Library/Application Support/NeoAPRS", "data in ~/Library/"),
        (r"C:\Users\Kalle Virta", r"data in C:\Users\Kalle Virta\AppData\Local\NeoAPRS", r"data in ~\AppData\Local"),
        (r"C:\Users\kalle", r'{"data": "c:\\users\\KALLE\\AppData"}', r'{"data": "~\\AppData"}'),
        (r"C:\Users\kalle", "data in C:/Users/kalle/AppData", "data in ~/AppData"),
        ("/var/lib/neoaprs", "data in /var/lib/neoaprs/data", "data in ~/data"),
    ],
)
def test_the_home_folder_is_a_tilde_in_the_shape_of_every_system(home: str, said: str, shown: str) -> None:
    hidden = Personal(home, "kalle", "shack").sub(said)
    assert shown in hidden and "kalle" not in hidden.lower()


def test_any_home_of_the_three_shapes_goes_also_one_that_is_not_this_accounts() -> None:
    names = Personal("/home/kalle", "kalle", "")
    text = r"/home/anna/x, /Users/bob/y, C:\Users\Eve\z, /var/home/kalle/w, /home/kalle"
    assert names.sub(text) == r"~/x, ~/y, ~\z, ~/w, ~"
    assert names.sub("/home/kalle is ready at /x/y") == "~ is ready at /x/y", "a name ends at a space"


def test_the_accounts_name_in_a_path_and_the_computers_name_as_a_word_are_hidden() -> None:
    names = Personal("/home/kalle", "kalle", "shack-pc.lan")
    said = "/media/kalle/usb/x; Dec 09 shack-pc neoaprs[12]: page at http://shack-pc.lan:7303/ (shack-pcs stays)"
    assert names.sub(said) == (
        "/media/<user>/usb/x; Dec 09 <computer> neoaprs[12]: page at http://<computer>:7303/ (shack-pcs stays)"
    )
    assert names.sub("sudo usermod -aG dialout kalle") == "sudo usermod -aG dialout kalle", "a word only when asked"
    assert names.sub("the radio Shack-PC") == "the radio Shack-PC", "the name as the system writes it"
    assert names.sub("sudo usermod -aG dialout kalle", words=True) == "sudo usermod -aG dialout <user>"


def test_a_name_that_is_a_call_or_an_ordinary_word_stays() -> None:
    names = Personal("/home/oh2gba", "oh2gba", "OH2GBA")
    assert names.sub("OH2GBA>APNEO,WIDE1-1:!6010.00N/02450.00E- /home/oh2gba/x", words=True) == (
        "OH2GBA>APNEO,WIDE1-1:!6010.00N/02450.00E- ~/x"
    )
    plain = Personal("/", "root", "localhost")
    assert plain.sub("/root/x on localhost by root") == "/root/x on localhost by root"


def test_the_daemons_log_is_written_without_them(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(personal, "here", lambda: Personal("/home/kalle", "kalle", "shack-pc"))
    handler = logging.FileHandler(tmp_path / "x.log", encoding="utf-8")
    handler.setFormatter(daemon._UtcFormatter("%(levelname)s  %(message)s"))
    record = logging.LogRecord(
        "neoaprs", logging.INFO, __file__, 1, "%s starting, data in %s", ("0.44", "/home/kalle/d"), None
    )
    try:
        raise OSError("no /home/kalle/d/x on shack-pc")
    except OSError:
        failed = logging.LogRecord("neoaprs", logging.ERROR, __file__, 1, "failed", (), sys.exc_info())
    handler.emit(record)
    handler.emit(failed)
    handler.close()
    text = (tmp_path / "x.log").read_text(encoding="utf-8")
    assert "INFO  0.44 starting, data in ~/d" in text and "no ~/d/x on <computer>" in text
    assert "kalle" not in text and "shack-pc" not in text


def test_every_member_of_the_bundle_is_written_without_them_also_an_old_log(tmp_path: Path) -> None:
    names = Personal(r"C:\Users\Kalle", "Kalle", "SHACK")
    members = [
        Member("summary.txt", "Data folder         C:\\Users\\Kalle\\AppData\\Local\\NeoAPRS\n"),
        Member("doctor.txt", "fix: sudo usermod -aG dialout Kalle\n"),
        Member("state.json", '{"port": "C:\\\\Users\\\\Kalle\\\\x", "host": "SHACK"}\n'),
        Member(
            "logs/neoaprs.log", "2026-11-01 10:00:00Z  INFO  NeoAPRS 0.43.0 starting, data in C:\\Users\\Kalle\\x\n"
        ),
        Member("packets.txt", "OH2XYZ>APRS:Kalle says hello\n"),
    ]
    path = tmp_path / "b.zip"
    write_zip(path, members, WHEN, personal=names)
    with zipfile.ZipFile(path) as made:
        texts = {name: made.read(name).decode() for name in made.namelist()}
    assert texts["summary.txt"] == "Data folder         ~\\AppData\\Local\\NeoAPRS\n"
    assert texts["doctor.txt"] == "fix: sudo usermod -aG dialout <user>\n"
    assert texts["state.json"] == '{"port": "~\\\\x", "host": "<computer>"}\n'
    assert texts["logs/neoaprs.log"].endswith("data in ~\\x\n")
    assert texts["packets.txt"] == "OH2XYZ>APRS:Kalle says hello\n", "a packet's words are the station's own"
