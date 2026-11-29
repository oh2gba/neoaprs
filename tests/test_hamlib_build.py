"""Tests for scripts/build-hamlib without a compiler or the network: pins, tarball names, the configure
line, the refusal of another archive, and the link checks on saved readelf, otool and PE output."""

import importlib.machinery
import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

from neoaprs import hamlib
from tests.conftest import ROOT
from tests.test_mercury_windows import make_pe

SCRIPT = ROOT / "scripts" / "build-hamlib"

READELF = """
Dynamic section at offset 0xb9ad88 contains 27 entries:
  Tag        Type                         Name/Value
 0x0000000000000001 (NEEDED)             Shared library: [libm.so.6]
 0x0000000000000001 (NEEDED)             Shared library: [libc.so.6]
 0x000000000000000c (INIT)               0x5000
"""
OTOOL = """rigctld:
\t/usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1351.0.0)
\t/System/Library/Frameworks/CoreFoundation.framework/Versions/A/CoreFoundation (compatibility version 150.0.0)
"""


@pytest.fixture
def build() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("build_hamlib", str(SCRIPT))
    spec = importlib.util.spec_from_loader("build_hamlib", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_the_script_has_the_pins_of_the_module_and_none_of_its_own(build: ModuleType) -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert '"neoaprs" / "hamlib.py"' in text
    assert "https://" not in text and not re.search(r"\b[0-9a-f]{40}\b|\b[0-9a-f]{64}\b", text)
    assert not re.search(r"\b\d+\.\d+\.\d+\b", text.replace("127.0.0.1", "")), "no version of Hamlib either"
    assert (build.VERSION, build.SOURCE_URL, build.SOURCE_SHA256) == (
        hamlib.VERSION,
        hamlib.SOURCE_URL,
        hamlib.SOURCE_SHA256,
    )


def test_the_previous_pin_is_built_from_its_own_archive_into_its_own_folder(build: ModuleType) -> None:
    build.use_previous()
    assert (build.VERSION, build.SOURCE_SHA256) == (hamlib.PREVIOUS_VERSION, hamlib.PREVIOUS_SHA256)
    assert build.SOURCE_URL == hamlib.SOURCE_URL.replace(hamlib.VERSION, hamlib.PREVIOUS_VERSION)
    assert build.tarball_name("x86_64", "linux") == f"hamlib-{hamlib.PREVIOUS_VERSION}-linux-x86_64.tar.gz"


def test_the_tarballs_are_named_for_the_version_the_system_and_the_machine(build: ModuleType) -> None:
    v = hamlib.VERSION
    assert build.tarball_name("x86_64", "linux") == f"hamlib-{v}-linux-x86_64.tar.gz"
    assert build.tarball_name("arm64", "linux") == f"hamlib-{v}-linux-aarch64.tar.gz"
    assert build.tarball_name("AMD64", "win32") == f"hamlib-{v}-windows-x86_64.tar.gz"
    assert build.tarball_name("arm64", "darwin") == f"hamlib-{v}-macos-arm64.tar.gz"


def test_the_configure_line_leaves_out_usb_and_the_extras_and_links_the_library_in(build: ModuleType) -> None:
    line = build.configure_line()
    assert line[0] == "./configure" and not any(word.startswith("--host") for word in line)
    for option in (
        "--without-libusb",
        "--without-cxx-binding",
        "--without-readline",
        "--without-indi",
        "--without-xml-support",
        "--disable-shared",
        "--enable-static",
    ):
        assert option in line
    assert build.configure_line(windows=True)[1] == "--host=x86_64-w64-mingw32"
    assert build.commands(jobs=4)[1] == ["make", "-j4"]
    assert build.commands(windows=True, jobs=4)[1] == ["make", "-j4", "LDFLAGS=-all-static"]


def test_an_archive_that_is_not_the_pinned_one_is_refused_before_anything_is_built(
    build: ModuleType, tmp_path: Path
) -> None:
    archive = tmp_path / f"hamlib-{hamlib.VERSION}.tar.gz"
    archive.write_bytes(b"not the release")
    with pytest.raises(build.BuildError, match="pinned SHA-256"):
        build.checked_source(archive)
    with pytest.raises(build.BuildError, match="pinned SHA-256"):
        build.checked_source(tmp_path / "missing.tar.gz")
    work = tmp_path / "work"
    assert build.main(["--source", str(archive), "--work", str(work), "--out", str(tmp_path / "out")]) == 1
    assert not (work / "work-native").exists() and not (tmp_path / "out" / "hamlib").exists()


def test_the_linux_program_needs_the_c_library_alone(build: ModuleType) -> None:
    assert build.needed_of(READELF) == ["libm.so.6", "libc.so.6"]
    assert build.check_needed(build.needed_of(READELF), READELF) == "needs: libm.so.6, libc.so.6"
    ok = ["libc.so.6", "libm.so.6", "libpthread.so.0", "libdl.so.2", "librt.so.1", "libgcc_s.so.1"]
    assert build.check_needed(ok, "")
    for foreign in ("libhamlib.so.4", "libusb-1.0.so.0", "libreadline.so.8", "libstdc++.so.6", "libxml2.so.2"):
        text = READELF.replace("[libm.so.6]", f"[{foreign}]")
        with pytest.raises(build.BuildError, match=re.escape(foreign)):
            build.check_needed(build.needed_of(text), text)


def test_the_mac_program_loads_the_systems_libraries_alone(build: ModuleType) -> None:
    assert build.check_mac_links(OTOOL) == OTOOL
    for foreign in ("/opt/homebrew/lib/libusb-1.0.0.dylib", "@rpath/libhamlib.4.dylib", "/usr/local/lib/libfoo.dylib"):
        with pytest.raises(build.BuildError):
            build.check_mac_links(OTOOL + f"\t{foreign} (compatibility version 1.0.0)\n")


def test_the_windows_program_imports_windows_dlls_alone_and_says_the_pinned_version(
    build: ModuleType, tmp_path: Path
) -> None:
    program = tmp_path / "rigctld.exe"
    ok = ["KERNEL32.dll", "msvcrt.dll", "WS2_32.dll", "ADVAPI32.dll", "USER32.dll"]
    words = f"Hamlib {hamlib.VERSION} 2026-06-21T13:07:37Z".encode("ascii")
    program.write_bytes(make_pe(ok, version=False) + words)
    assert build.check_windows(program) == "imports: " + ", ".join(sorted(ok, key=str.lower))
    for foreign in ("libwinpthread-1.dll", "libgcc_s_seh-1.dll", "libusb-1.0.dll", "libhamlib-4.dll"):
        program.write_bytes(make_pe([*ok, foreign], version=False) + words)
        with pytest.raises(build.BuildError):
            build.check_windows(program)
    program.write_bytes(make_pe(ok, version=False))
    with pytest.raises(build.BuildError, match="does not hold"):
        build.check_windows(program)
    program.write_bytes(make_pe(ok, machine=0x14C, version=False) + words)
    with pytest.raises(build.BuildError, match="machine"):
        build.check_windows(program)


def test_the_version_check_wants_the_pinned_release(build: ModuleType) -> None:
    said = f"rigctld Hamlib {hamlib.VERSION} 2026-06-21T13:07:37Z SHA=40f63488f 64-bit\n"
    assert build.check_version(said) == said.strip()
    with pytest.raises(build.BuildError):
        build.check_version(said.replace(hamlib.VERSION, "4.6.5"))


def test_the_folder_holds_the_stripped_program_its_licences_and_where_its_source_is(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tree = tmp_path / "hamlib-tree"
    (tree / "tests").mkdir(parents=True)
    for name in build.SHIPPED:
        (tree / name).write_text(name)
    (tree / "tests" / "rigctld").write_bytes(b"\x7fELF")
    stripped: list[list[str]] = []
    monkeypatch.setattr(build.buildtool, "run", lambda command: stripped.append(command) or "")
    folder = build.stage(tree, tree / "tests" / "rigctld", tmp_path / "out")
    assert sorted(path.name for path in folder.iterdir()) == sorted(
        ["rigctld", "SOURCE.txt", "COPYING", "COPYING.LIB", "LICENSE", "AUTHORS"]
    )
    assert stripped == [["strip", str(folder / "rigctld")]]
    offer = (folder / "SOURCE.txt").read_text(encoding="utf-8")
    for needed in (hamlib.SOURCE_URL, hamlib.SOURCE_SHA256, " ".join(build.configure_line()), "No patches"):
        assert needed in offer
    (tree / "AUTHORS").unlink()
    with pytest.raises(build.BuildError, match="AUTHORS"):
        build.stage(tree, tree / "tests" / "rigctld", tmp_path / "out")


def test_the_usage_prints_without_building() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"], check=False, capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0 and "usage: build-hamlib" in done.stdout
    for option in ("--windows", "--out", "--tar", "--install", "--source", "--previous"):
        assert option in done.stdout
