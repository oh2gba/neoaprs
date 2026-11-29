"""Tests for the AppImage's menu entry and icon in the user's folders (neoaprs/desktop/entry.py)."""

import logging
import sys
import threading
from pathlib import Path

import pytest

from neoaprs.desktop import entry

# (the menu entry is the Linux AppImage's: its paths are POSIX paths)
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="the AppImage's menu entry is Linux's")

IMAGE = "/home/oh2gba/Apps/NeoAPRS x86_64.AppImage"


def icon(tmp_path: Path, data: bytes = b"\x89PNG one") -> Path:
    path = tmp_path / "AppDir" / "neoaprs.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def fields(base: Path) -> dict[str, str]:
    lines = entry.entry_file(base).read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines[1:] if "=" in line)


def test_the_appimage_writes_an_entry_named_as_the_program_with_its_icon_pointing_at_the_file_that_runs(
    tmp_path: Path,
) -> None:
    base = tmp_path / "share"
    said = entry.keep(IMAGE, icon(tmp_path), base, exists=lambda path: True)
    assert entry.entry_file(base) == base / "applications" / "neoaprs.desktop" and IMAGE in said
    got = fields(base)
    assert got["TryExec"] == IMAGE and got["Exec"] == f'"{IMAGE}"', "the spec's quoting of a path with a space"
    assert got["Icon"] == "neoaprs" == got["StartupWMClass"] and got["X-NeoAPRS-AppImage"] == "true"
    assert entry.icon_file(base).read_bytes() == b"\x89PNG one"
    assert entry.icon_file(base) == base / "icons" / "hicolor" / "256x256" / "apps" / "neoaprs.png"
    assert entry.keep(IMAGE, icon(tmp_path), base) == "", "nothing is written again when nothing changed"


def test_a_moved_appimage_points_the_entry_at_its_new_place_and_a_new_icon_replaces_the_old(tmp_path: Path) -> None:
    base = tmp_path / "share"
    entry.keep(IMAGE, icon(tmp_path), base)
    moved = "/opt/NeoAPRS.AppImage"
    assert moved in entry.keep(moved, icon(tmp_path, b"\x89PNG two"), base)
    assert fields(base)["TryExec"] == moved and entry.icon_file(base).read_bytes() == b"\x89PNG two"


def test_an_entry_whose_appimage_is_gone_is_removed_by_the_next_neoaprs_that_is_no_appimage(tmp_path: Path) -> None:
    base = tmp_path / "share"
    entry.keep(IMAGE, icon(tmp_path), base)
    assert entry.keep(None, None, base, exists=lambda path: path == IMAGE) == "", "still there: kept"
    assert "removed" in entry.keep(None, None, base, exists=lambda path: False)
    assert not entry.entry_file(base).exists() and not entry.icon_file(base).exists()


def test_another_programs_entry_of_that_name_is_never_touched(tmp_path: Path) -> None:
    base = tmp_path / "share"
    mine = entry.entry_file(base)
    mine.parent.mkdir(parents=True)
    mine.write_text("[Desktop Entry]\nType=Application\nName=My NeoAPRS\nExec=/usr/bin/neoaprs app\n", encoding="utf-8")
    assert "another program's" in entry.keep(IMAGE, icon(tmp_path), base)
    assert entry.keep(None, None, base, exists=lambda path: False) == ""
    assert mine.read_text(encoding="utf-8").startswith("[Desktop Entry]\nType=Application\nName=My NeoAPRS")


def test_at_the_start_the_entry_is_the_running_appimages_and_a_folder_that_cannot_be_written_is_a_log_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    appdir = icon(tmp_path).parent
    monkeypatch.setattr("neoaprs.cli.servicecmd.appimage_file", lambda: IMAGE)
    base = tmp_path / "share"
    entry.keep_here({"XDG_DATA_HOME": str(base), "APPDIR": str(appdir)})
    assert fields(base)["TryExec"] == IMAGE and entry.icon_file(base).is_file()
    blocked = tmp_path / "blocked"
    blocked.write_text("a file, not a folder", encoding="utf-8")
    entry.keep_here({"XDG_DATA_HOME": str(blocked), "APPDIR": str(appdir)})
    assert any(m.startswith("the menu entry could not be written") for m in caplog.messages)


def test_a_relative_data_home_is_ignored_as_the_base_directory_spec_says(monkeypatch: pytest.MonkeyPatch) -> None:
    assert entry.data_home({"XDG_DATA_HOME": "share"}) == Path.home() / ".local" / "share"
    assert entry.data_home({"XDG_DATA_HOME": "/x/share"}) == Path("/x/share")


def test_a_path_with_quotes_a_percent_a_backslash_and_more_is_written_and_read_back_by_the_specs_rules(
    tmp_path: Path,
) -> None:
    base = tmp_path / "share"
    odd = '/home/oh2gba/Apps/Neo "100%" \\new $HOME `x` ä  .AppImage '
    entry.keep(odd, None, base)
    got = fields(base)
    assert got["TryExec"] == '/home/oh2gba/Apps/Neo "100%" \\\\new $HOME `x` ä  .AppImage\\s'
    assert got["Exec"] == '"/home/oh2gba/Apps/Neo \\\\"100%%\\\\" \\\\\\\\new \\\\$HOME \\\\`x\\\\` ä  .AppImage "'
    assert entry._image_of(entry.entry_file(base).read_text(encoding="utf-8")) == odd
    assert entry.keep(odd, None, base) == "", "read back as the same file: nothing written again"
    assert entry.keep(None, None, base, exists=lambda path: path == odd) == "", "the file is there: the entry stays"


@pytest.mark.parametrize(
    "bad", ["/home/oh2gba/Neo\nExec=/bin/evil.AppImage", "/home/oh2gba/Neo\t.AppImage", "/x/Neo\x7f"]
)
def test_a_path_with_a_control_character_writes_no_entry_and_says_so(tmp_path: Path, bad: str) -> None:
    base = tmp_path / "share"
    assert "cannot name" in entry.keep(bad, icon(tmp_path), base)
    assert not entry.entry_file(base).parent.exists()


def test_an_appimage_path_that_is_no_text_writes_no_entry_and_the_app_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.desktop")
    monkeypatch.setattr("neoaprs.cli.servicecmd.appimage_file", lambda: "/home/oh2gba/Neo\udcff.AppImage")
    base = tmp_path / "share"
    entry.keep_here({"XDG_DATA_HOME": str(base), "APPDIR": str(icon(tmp_path).parent)})
    assert not entry.entry_file(base).parent.exists(), "no entry, not even a .part file"
    assert any("cannot name" in m for m in caplog.messages)


def test_no_home_folder_is_a_log_line_and_the_app_starts(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def no_home() -> Path:
        raise RuntimeError("Could not determine home directory.")

    monkeypatch.setattr("neoaprs.cli.servicecmd.appimage_file", lambda: IMAGE)
    monkeypatch.setattr(Path, "home", no_home)
    entry.keep_here({})
    assert any(m.startswith("the menu entry could not be written") for m in caplog.messages)


def test_at_the_start_the_entry_is_written_beside_the_app_not_before_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = threading.Event()
    go_on = threading.Event()

    def slow_home(environ: object) -> Path:
        started.set()
        go_on.wait()
        return tmp_path / "share"

    monkeypatch.setattr("neoaprs.cli.servicecmd.appimage_file", lambda: IMAGE)
    monkeypatch.setattr(entry, "data_home", slow_home)
    thread = entry.keep_beside({})
    assert started.wait(10) and thread.is_alive() and thread.daemon, "the start went on while the entry waits"
    go_on.set()
    thread.join(10)
    assert fields(tmp_path / "share")["TryExec"] == IMAGE


@pytest.mark.parametrize("dangling", [False, True])
def test_a_symlink_in_the_entrys_place_is_another_programs_and_left_as_it_is(tmp_path: Path, dangling: bool) -> None:
    base = tmp_path / "share"
    target = tmp_path / "dotfiles" / "neoaprs.desktop"
    if not dangling:
        target.parent.mkdir()
        target.write_text(entry.entry_text("/old/NeoAPRS.AppImage"), encoding="utf-8")
    link = entry.entry_file(base)
    link.parent.mkdir(parents=True)
    link.symlink_to(target)
    assert "another program's" in entry.keep(IMAGE, icon(tmp_path), base)
    assert entry.keep(None, None, base, exists=lambda path: False) == ""
    assert link.is_symlink() and link.readlink() == target
    assert dangling or entry._image_of(target.read_text(encoding="utf-8")) == "/old/NeoAPRS.AppImage"
    assert not entry.icon_file(base).exists()


def test_the_icon_goes_only_with_our_own_entry(tmp_path: Path) -> None:
    base = tmp_path / "share"
    theirs = entry.entry_file(base)
    theirs.parent.mkdir(parents=True)
    theirs.write_text("[Desktop Entry]\nType=Application\nName=NeoAPRS\nTryExec=/gone\n", encoding="utf-8")
    users_icon = entry.icon_file(base)
    users_icon.parent.mkdir(parents=True)
    users_icon.write_bytes(b"\x89PNG the user's")
    assert entry.keep(None, None, base, exists=lambda path: False) == ""
    assert users_icon.read_bytes() == b"\x89PNG the user's"
