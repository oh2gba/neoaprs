"""Tests for the AppImage's menu entry and icon in the user's folders (neoaprs/desktop/entry.py)."""

import sys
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
