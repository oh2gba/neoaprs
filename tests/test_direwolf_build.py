"""Tests for the Direwolf build (scripts/build-direwolf, packaging/direwolf/, scripts/buildtool.py)
without a compiler or the network: pins, tarball names, the configure line, the patches and the
link, banner and import-table checks.
"""

import importlib.machinery
import importlib.util
import io
import re
import subprocess
import sys
import tarfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

from neoaprs import direwolf
from tests.conftest import ROOT
from tests.support.ptyline import posix_only
from tests.test_mercury_windows import make_pe

SCRIPT = ROOT / "scripts" / "build-direwolf"
PACKAGING = ROOT / "packaging" / "direwolf"


@pytest.fixture(scope="module")
def build() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("build_direwolf", str(SCRIPT))
    spec = importlib.util.spec_from_loader("build_direwolf", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_the_script_has_the_pins_of_the_program_and_none_of_its_own() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert '"neoaprs" / "direwolf.py"' in text, (
        "the pins are read out of the daemon's module as text (the container's Python 3.10 cannot import it)"
    )
    assert "https://" not in text and not re.search(r"\b[0-9a-f]{40}\b|\b[0-9a-f]{64}\b", text)
    assert not re.search(r"\b\d+\.\d+\.\d+\b", text.replace("127.0.0.1", "")), "no version of Direwolf either"


def test_the_script_takes_the_values_it_builds_from_the_pins_and_builds_nothing_while_the_sha256_is_not_pinned(
    build: ModuleType, tmp_path: Path
) -> None:
    assert (build.VERSION, build.SOURCE_COMMIT, build.SOURCE_URL, build.SOURCE_SHA256, build.BANNER) == (
        direwolf.VERSION,
        direwolf.SOURCE_COMMIT,
        direwolf.SOURCE_URL,
        direwolf.SOURCE_SHA256,
        direwolf.BANNER,
    )
    with pytest.raises(
        build.BuildError, match="not pinned" if not direwolf.SOURCE_SHA256 else "could not be fetched|is not the file"
    ):
        # (a file that is not there: nothing outside this machine is asked)
        build.buildtool.fetch_source(
            (tmp_path / "none.tar.gz").as_uri(),
            direwolf.SOURCE_SHA256 or "",
            "none.tar.gz",
            "test",
            pause=lambda seconds: None,  # (the three tries at once)
        )


def source_archive(tmp_path: Path, link: str) -> Path:
    """An archive shaped like Direwolf's: one folder with CMakeLists.txt, CHANGES.md and a symbolic
    link debian/changelog to LINK."""
    archive = tmp_path / "source.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name in ("top/CMakeLists.txt", "top/CHANGES.md"):
            info = tarfile.TarInfo(name)
            info.size = 3
            tar.addfile(info, io.BytesIO(b"abc"))
        info = tarfile.TarInfo("top/debian/changelog")
        info.type, info.linkname = tarfile.SYMTYPE, link
        tar.addfile(info)
    return archive


def test_a_relative_link_inside_the_source_is_unpacked_where_an_old_python_refuses_it_and_one_that_leaves_the_tree_is_refused(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # (Python 3.10, the build container's: a link is resolved from the destination, not from its own
    # folder)
    def old_python(member: tarfile.TarInfo, dest: str) -> tarfile.TarInfo:
        if member.issym():
            raise tarfile.LinkOutsideDestinationError(member, dest)
        return real(member, dest)

    real = tarfile.data_filter
    monkeypatch.setattr(tarfile, "data_filter", old_python)
    # Direwolf's own debian/changelog.
    tree = build.buildtool.unpack(
        source_archive(tmp_path, "../CHANGES.md"), tmp_path / "work", "CMakeLists.txt", "Direwolf"
    )
    assert (tree / "CMakeLists.txt").read_bytes() == b"abc"
    # (a symbolic link needs a right on Windows that a test does not have)
    if sys.platform != "win32":
        assert (tree / "debian" / "changelog").read_bytes() == b"abc"
    for leaving in ("../../../outside", "/etc/passwd", "../../../etc/passwd"):
        with pytest.raises(tarfile.LinkOutsideDestinationError):
            build.buildtool.unpack(source_archive(tmp_path, leaving), tmp_path / "work", "CMakeLists.txt", "Direwolf")


def test_the_tarballs_are_named_for_the_version_and_the_machine(build: ModuleType) -> None:
    assert build.tarball_name("x86_64", "linux") == f"direwolf-{direwolf.VERSION}-linux-x86_64.tar.gz"
    assert build.tarball_name("arm64", "linux") == f"direwolf-{direwolf.VERSION}-linux-aarch64.tar.gz"
    assert build.tarball_name("aarch64", "win32") == f"direwolf-{direwolf.VERSION}-windows-x86_64.tar.gz"


def test_the_configure_leaves_out_what_neoaprs_does_not_use_and_the_windows_build_is_static_with_the_toolchain_file(
    build: ModuleType, tmp_path: Path
) -> None:
    (configure, make) = build.commands(tmp_path)
    for flag in (
        "-DOPTIONAL_DNSSD=OFF",
        "-DUNITTEST=OFF",
        "-DCMAKE_DISABLE_FIND_PACKAGE_GPSD=ON",
        "-DCMAKE_DISABLE_FIND_PACKAGE_hamlib=ON",
        "-DCMAKE_DISABLE_FIND_PACKAGE_gpiod=ON",
        "-DCMAKE_BUILD_TYPE=Release",
    ):
        assert flag in configure
    assert "-DCMAKE_EXE_LINKER_FLAGS=-Wl,--enable-new-dtags -Wl,-rpath,$ORIGIN/lib" in configure and make[-4:] == [
        "direwolf",
        "gen_packets",
        "atest",
        "cm108",
    ]
    (configure, make) = build.commands(tmp_path, windows=True)
    assert (
        f"-DCMAKE_TOOLCHAIN_FILE={PACKAGING / 'mingw-w64.cmake'}" in configure
        and "-DCMAKE_EXE_LINKER_FLAGS=-static -s" in configure
        and make[-1] == "direwolf"
    )
    toolchain = (PACKAGING / "mingw-w64.cmake").read_text(encoding="utf-8")
    for line in (
        "set(CMAKE_SYSTEM_NAME Windows)",
        "set(CMAKE_C_COMPILER x86_64-w64-mingw32-gcc)",
        "set(CMAKE_CXX_COMPILER x86_64-w64-mingw32-g++)",
        "set(CMAKE_RC_COMPILER x86_64-w64-mingw32-windres)",
        "set(CMAKE_FIND_ROOT_PATH /usr/x86_64-w64-mingw32)",
    ):
        assert line in toolchain


def test_the_six_patches_are_there_in_their_order_and_say_what_they_change(build: ModuleType) -> None:
    assert build.PATCHES == (
        "loopback.patch",
        "flush.patch",
        "quit.patch",
        "txlevel.patch",
        "rxlevel.patch",
        "confpath.patch",
    )
    texts = {name: (PACKAGING / name).read_text(encoding="utf-8") for name in build.PATCHES}
    assert {line[6:] for line in texts["loopback.patch"].splitlines() if line.startswith("+++ b/")} == set(
        build.LISTENER_FILES
    )
    added = [
        line for line in texts["loopback.patch"].splitlines() if line.startswith("+") and not line.startswith("+++")
    ]
    assert len(added) == 6 and all("INADDR_LOOPBACK" in line or 'getaddrinfo("127.0.0.1"' in line for line in added)
    assert "+\tfflush (stdout);" in texts["flush.patch"]
    assert (
        '"hP:B:gjJD:U:c:px:r:b:n:d:q:t:ul:L:Sa:E:T:e:X:AI:i:Q"' in texts["quit.patch"]
        and "cleanup_linux (0);" in texts["quit.patch"]
        and "cleanup_win (CTRL_C_EVENT);" in texts["quit.patch"]
    )
    assert (
        '"hP:B:gjJD:U:c:px:r:b:n:d:q:t:ul:L:Sa:E:T:e:X:AI:i:QG:"' in texts["txlevel.patch"]
        and "+static int audio_amplitude = 100;" in texts["txlevel.patch"]
    )
    assert (
        '"hP:B:gjJD:U:c:px:r:b:n:d:q:t:ul:L:Sa:E:T:e:X:AI:i:QG:R:"' in texts["rxlevel.patch"]
        and build.LEVEL_LINE in texts["rxlevel.patch"]
    )
    assert (
        "audio_amplitude" not in texts["rxlevel.patch"]
        and "+\t" + build.CONF_PATH_LINE in texts["confpath.patch"]
        and "-\tchar config_file[100];" in texts["confpath.patch"]
    )


def test_the_link_check_refuses_what_the_folder_does_not_carry(build: ModuleType, tmp_path: Path) -> None:
    (tmp_path / "lib").mkdir()
    for name in build.OWN_LIBS:
        (tmp_path / "lib" / name).write_bytes(b"")
    ldd = (
        "\tlinux-vdso.so.1 (0x1)\n\tlibasound.so.2 => {asound} (0x2)\n\tlibudev.so.1 => {udev} (0x3)\n\tlibm.so.6 => /lib/libm.so.6 (0x4)\n\tlibc.so.6 => /lib/libc.so.6 (0x5)\n"
        "\t/lib64/ld-linux-x86-64.so.2 (0x6)\n"
    )
    good = ldd.format(asound=tmp_path / "lib" / "libasound.so.2", udev=tmp_path / "lib" / "libudev.so.1")
    check = build.buildtool.check_links
    assert "libudev.so.1" in check(
        tmp_path / "direwolf", tmp_path, build.NEEDED_OK, build.NEEDED_NEVER, build.OWN_LIBS, lambda command: good
    )
    # (glibc's own, on x86-64: the first real build linked it)
    mvec = good + "\tlibmvec.so.1 => /lib/x86_64-linux-gnu/libmvec.so.1 (0x8)\n"
    assert "libmvec.so.1" in check(
        tmp_path / "direwolf", tmp_path, build.NEEDED_OK, build.NEEDED_NEVER, build.OWN_LIBS, lambda command: mvec
    )
    for extra in (
        "libgps.so.28 => /usr/lib/libgps.so.28 (0x7)",
        "libhamlib.so.4 => /usr/lib/libhamlib.so.4 (0x7)",
        "libgpiod.so.2 => /usr/lib/libgpiod.so.2 (0x7)",
        "libavahi-client.so.3 => /usr/lib/x (0x7)",
        "libfoo.so.1 => not found",
    ):
        with pytest.raises(build.BuildError):
            check(
                tmp_path / "direwolf",
                tmp_path,
                build.NEEDED_OK,
                build.NEEDED_NEVER,
                build.OWN_LIBS,
                lambda command, extra=extra: good + f"\t{extra}\n",
            )
    with pytest.raises(build.BuildError, match="libudev.so.1 is not taken from"):
        check(
            tmp_path / "direwolf",
            tmp_path,
            build.NEEDED_OK,
            build.NEEDED_NEVER,
            build.OWN_LIBS,
            lambda command: ldd.format(asound=tmp_path / "lib" / "libasound.so.2", udev="/usr/lib/libudev.so.1"),
        )


def test_the_banner_must_say_the_pinned_release_with_cm108_ptt_alone(build: ModuleType) -> None:
    banner = f"Dire Wolf Release {direwolf.VERSION}, November 2025\nIncludes optional support for:  cm108-ptt\n"
    assert build.check_banner(banner) == f"Dire Wolf Release {direwolf.VERSION}, November 2025, optional: cm108-ptt"
    for wrong in (
        banner.replace(direwolf.VERSION, "1.8.0"),
        banner.replace(" cm108-ptt", " hamlib cm108-ptt"),
        banner.replace(" cm108-ptt", " cm108-ptt dns-sd"),
        banner.replace(" cm108-ptt", " gpsd"),
        banner.splitlines()[0],
    ):
        with pytest.raises(build.BuildError):
            build.check_banner(wrong)


def test_the_windows_program_names_windows_dlls_alone_and_holds_the_banner_bytes(
    build: ModuleType, tmp_path: Path
) -> None:
    program = tmp_path / "direwolf.exe"
    ok = ["KERNEL32.dll", "msvcrt.dll", "WINMM.dll", "WS2_32.dll", "SETUPAPI.dll", "ADVAPI32.dll", "USER32.dll"]
    program.write_bytes(make_pe(ok, version=False) + direwolf.BANNER.encode("ascii") + b"\0")
    assert build.check_windows(tmp_path) == "imports: " + ", ".join(sorted(ok, key=str.lower))
    for foreign in ("libwinpthread-1.dll", "DSOUND.dll", "libgcc_s_seh-1.dll"):
        program.write_bytes(make_pe([*ok, foreign], version=False) + direwolf.BANNER.encode("ascii"))
        with pytest.raises(build.BuildError):
            build.check_windows(tmp_path)
    program.write_bytes(make_pe(ok, version=False))
    with pytest.raises(build.BuildError, match="banner"):
        build.check_windows(tmp_path)


def test_the_usage_prints() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"], check=False, capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0 and "usage: build-direwolf" in done.stdout
    for option in ("--windows", "--out", "--tar", "--install", "--source"):
        assert option in done.stdout


def test_the_patches_apply_to_the_pinned_source_and_each_is_held_in_it_after(build: ModuleType, tmp_path: Path) -> None:
    archive = build.buildtool.cache_dir() / f"direwolf-{direwolf.VERSION}-{direwolf.SOURCE_COMMIT[:8]}.tar.gz"
    if (
        not direwolf.SOURCE_SHA256
        or not archive.is_file()
        or build.sha256(archive) != direwolf.SOURCE_SHA256
        or sys.platform == "win32"
    ):
        pytest.skip("the pinned source archive is in the build cache after any build of Direwolf")
    tree = build.buildtool.unpack(archive, tmp_path / "work", "CMakeLists.txt", "Direwolf")
    build.apply_patches(tree)
    assert (
        (tree / "data" / "tocalls.yaml").is_file()
        and (tree / "data" / "symbols-new.txt").is_file()
        and (tree / "external" / "geotranz" / "readme.txt").is_file()
    )
    assert "Copyright (c) 1998 Todd C. Miller" in build.notices(tree)


# (the scripts that build the Linux packages are run: GitHub's Windows runner has a bash, which is
# no place to run them)
@posix_only
@pytest.mark.parametrize(
    ("script", "tools", "arch"),
    [("build-deb", "$app/tools", ("--arch", "amd64")), ("build-appimage", "$app/usr/tools", ())],
)
def test_the_linux_packages_carry_direwolf_without_its_utilities_and_a_build_must_say_whether_it_does(
    script: str, tools: str, arch: tuple[str, ...], tmp_path: Path
) -> None:
    text = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    assert f'tar -xzf "$direwolf" -C "{tools}" --exclude=\'direwolf/dev\'' in text, (
        "the folder where neoaprs/bundled.py looks (<sys.prefix>/tools/direwolf), its dev/ left out"
    )
    assert (
        "lib/libasound.so.2 lib/libudev.so.1 share/alsa/alsa.conf data/tocalls.yaml data/symbols-new.txt LICENSE SOURCE.txt"
        in text
    )
    mercury = tmp_path / "mercury-1.9.27-linux-x86_64.tar.gz"
    mercury.write_bytes(b"")

    def run(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "bash",
                str(ROOT / "scripts" / script),
                *arch,
                "--mercury",
                str(mercury),
                *args,
                "--out",
                str(tmp_path / "out"),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )

    refused = run()
    assert refused.returncode == 2 and "--direwolf TARBALL" in refused.stderr and "--no-direwolf" in refused.stderr, (
        "a release can never silently lack Direwolf"
    )
    arm = tmp_path / "direwolf-1.8.1-linux-aarch64.tar.gz"
    arm.write_bytes(b"")
    assert run("--direwolf", str(arm)).returncode == 2, "a program of another architecture"
    assert run("--direwolf", str(arm), "--no-direwolf").returncode == 2
    x86 = tmp_path / "direwolf-1.8.1-linux-x86_64.tar.gz"
    x86.write_bytes(b"")
    alone = subprocess.run(
        [
            "bash",
            str(ROOT / "scripts" / script),
            *arch,
            "--no-mercury",
            "--direwolf",
            str(x86),
            "--out",
            str(tmp_path / "out"),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert alone.returncode == 2 and "--direwolf needs --mercury" in alone.stderr, (
        "a package with Direwolf and no Mercury would offer the Sound card type with no list of sound cards"
    )


def _load(name: str, path: Path) -> ModuleType:
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def _tarball(path: Path, files: dict[str, bytes]) -> Path:
    import io
    import tarfile

    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


def test_the_windows_app_takes_direwolf_with_its_data_and_nothing_that_is_not_the_pinned_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle = _load("bundle_tool", ROOT / "packaging" / "windows" / "bundle_tool.py")
    tool = bundle.TOOLS["direwolf"]
    monkeypatch.setattr(direwolf, "SOURCE_SHA256", "ab" * 32)
    offer = f"Direwolf {direwolf.VERSION}, WB2OSZ's sound-card modem\nCommit: {direwolf.SOURCE_COMMIT}\nSHA-256 of the source archive: {'ab' * 32}\n".encode()
    files = {
        "direwolf/direwolf.exe": b"MZ program",
        "direwolf/SOURCE.txt": offer,
        "direwolf/LICENSE": b"GPL",
        "direwolf/LICENSE-hidapi.txt": b"BSD",
        "direwolf/data/tocalls.yaml": b"tocalls",
        "direwolf/data/symbols-new.txt": b"symbols",
    }
    archive = _tarball(tmp_path / bundle.tarball_name(tool), files)
    with pytest.raises(SystemExit, match="is bundled after Mercury"):
        # (an app folder without Mercury: the Sound card type would have no list of sound cards)
        bundle.main(["direwolf", str(tmp_path / "NeoAPRS"), str(archive)])
    (tmp_path / "NeoAPRS" / "bin" / "mercury").mkdir(parents=True)
    (tmp_path / "NeoAPRS" / "bin" / "mercury" / "mercury.exe").write_bytes(b"MZ")
    assert bundle.main(["direwolf", str(tmp_path / "NeoAPRS"), str(archive)]) == 0
    folder = tmp_path / "NeoAPRS" / "bin" / "direwolf"
    assert sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()) == [
        "LICENSE",
        "LICENSE-hidapi.txt",
        "SOURCE.txt",
        "data/symbols-new.txt",
        "data/tocalls.yaml",
        "direwolf.exe",
    ]
    for number, (override, message) in enumerate(
        (
            (("direwolf/data/other.txt", b"x"), "not a file the app takes"),
            (("direwolf/lib/x.dll", b"MZ"), "not a file the app takes"),
            (("direwolf/direwolf.exe", b"\x7fELF"), "not a program for Windows"),
            (("direwolf/SOURCE.txt", b"Direwolf 0.0.1,"), "not a Direwolf built from the pinned source"),
        )
    ):
        (tmp_path / str(number)).mkdir()
        bad = _tarball(tmp_path / str(number) / bundle.tarball_name(tool), {**files, override[0]: override[1]})
        with pytest.raises(SystemExit, match=message):
            bundle.unpack(tool, bad, tmp_path / f"out-{number}")
        assert not (tmp_path / f"out-{number}").exists()
    missing = {k: v for k, v in files.items() if k != "direwolf/data/tocalls.yaml"}
    (tmp_path / "m").mkdir()
    with pytest.raises(SystemExit, match="or a data file"):
        bundle.unpack(tool, _tarball(tmp_path / "m" / bundle.tarball_name(tool), missing), tmp_path / "out-m")
    monkeypatch.setattr(direwolf, "SOURCE_SHA256", "")
    with pytest.raises(SystemExit, match="a pinned SHA-256"):
        bundle.unpack(tool, archive, tmp_path / "out-unpinned")


def test_the_windows_smoke_check_wants_the_pinned_release_cm108_ptt_alone_and_neoaprss_options() -> None:
    smoke = _load("smoke_direwolf", ROOT / "packaging" / "windows" / "smoke_direwolf.py")
    said = (
        f"Dire Wolf Release {direwolf.VERSION}, November 2025\nIncludes optional support for:  cm108-ptt\n\nUsage: direwolf [options] [ - | stdin | UDP:nnnn ]\n"
        "    -Q             Exit cleanly at the end of standard input.\n    -G pct         Transmit level, 1 to 100 percent of full scale.\n"
        "    -R ms          Receive level of channel 0 every ms milliseconds.\n"
    )
    assert smoke.check(said) == []
    assert (
        len(smoke.check(said.replace(" cm108-ptt", " hamlib cm108-ptt").replace("-G pct", "").replace("-R ms", "")))
        == 3
    )
    assert smoke.check(said.replace(direwolf.VERSION, "1.7.0"))


def test_the_windows_build_makes_atest_only_when_asked_and_never_for_a_tarball(
    build: ModuleType, tmp_path: Path
) -> None:
    assert build.commands(tmp_path, windows=True)[1][-1] == "direwolf"
    assert build.commands(tmp_path, windows=True, atest=True)[1][-2:] == ["direwolf", "atest"]
    for extra in ([], ["--windows", "--tar"]):
        done = subprocess.run(
            [sys.executable, str(SCRIPT), "--with-atest", *extra],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert done.returncode == 1 and "--with-atest is for --windows without --tar" in done.stderr


# The PTT open of the pinned src/ptt.c, as far as the build's check reads it
PTT_C = """    else {
        /* O_NONBLOCK added in version 0.9. */
        fd = open (audio_config_p->achan[ch].octrl[ot].ptt_device, O_RDONLY | O_NONBLOCK);
    }
    RTS_OFF(fd);
"""


@pytest.mark.parametrize(
    ("change", "refused"),
    [
        (lambda text: text, ""),
        (lambda text: text.replace("RTS_OFF(fd);", "cfsetospeed(&ts, B9600);\n    RTS_OFF(fd);"), "sets a speed"),
        (lambda text: text.replace(" | O_NONBLOCK", ""), "O_NONBLOCK"),
    ],
    ids=["as-pinned", "cfsetospeed", "blocking-open"],
)
def test_a_direwolf_whose_ptt_sets_a_speed_or_opens_blocking_fails_the_build_by_name(
    build: ModuleType, tmp_path: Path, change: Callable[[str], str], refused: str
) -> None:
    """NeoAPRS's park of the keying port at speed 0 holds only while Direwolf sets none (docs/mercury.md)."""
    (tmp_path / "src").mkdir()
    (tmp_path / build.PTT_FILE).write_text(change(PTT_C), encoding="latin-1")
    if not refused:
        build.check_keying(tmp_path)
        return
    with pytest.raises(build.BuildError, match=refused) as raised:
        build.check_keying(tmp_path)
    assert "src/ptt.c" in str(raised.value) and "docs/mercury.md" in str(raised.value)
    assert "check_keying(tree)" in SCRIPT.read_text(encoding="utf-8")


class Served:
    """An opener that serves one answer after the other and a pause that only counts."""

    def __init__(self, *answers: bytes) -> None:
        self.answers = list(answers)
        self.pauses: list[float] = []

    def __call__(self, url: str, agent: str) -> io.BytesIO:
        return io.BytesIO(self.answers.pop(0))


def fetch_with(build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, served: Served, good: bytes) -> Path:
    import hashlib

    monkeypatch.setenv("NEOAPRS_BUILD_CACHE", str(tmp_path / "cache"))
    return build.buildtool.fetch_source(
        "https://example.invalid/a.tar.gz",
        hashlib.sha256(good).hexdigest(),
        "a.tar.gz",
        "test",
        opener=served,
        pause=served.pauses.append,
    )


def test_a_source_that_comes_wrong_twice_and_then_right_is_taken_after_two_pauses(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served = Served(b"<!DOCTYPE html>", b"", b"the archive")
    found = fetch_with(build, tmp_path, monkeypatch, served, b"the archive")
    assert found.read_bytes() == b"the archive" and len(served.pauses) == 2
    assert not found.with_name(found.name + ".part").exists()


def test_a_source_that_comes_wrong_three_times_fails_and_says_what_was_served(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served = Served(b"<!DOCTYPE html><html>", b"<!DOCTYPE html><html>", b"<!DOCTYPE html><html>")
    with pytest.raises(
        build.BuildError, match=r"is not the file with SHA-256 .*got 21 bytes starting with '<!DOCTYPE html>"
    ):
        fetch_with(build, tmp_path, monkeypatch, served, b"the archive")
    assert not served.answers and len(served.pauses) == 2
    assert not list((tmp_path / "cache").iterdir()), "nothing wrong is kept"


def tar_bytes(extra: bytes = b"", mtime: int = 0, mode: int = 0o644, pax: bool = False) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as tar:
        if pax:
            tar.pax_headers = {"comment": "another packing"}
        info = tarfile.TarInfo("top/file")
        info.size, info.mtime, info.mode, info.uname = 3000 + len(extra), mtime, mode, "x" if pax else ""
        tar.addfile(info, io.BytesIO(b"abc" * 1000 + extra))
    return out.getvalue()


def gzipped(data: bytes, level: int) -> bytes:
    import gzip

    return gzip.compress(data, level, mtime=0)


def files_pin(build: ModuleType, tmp_path: Path, tar: bytes) -> str:
    path = tmp_path / "pin.tar.gz"
    path.write_bytes(gzipped(tar, 5))
    found = build.buildtool.files_sha256(path)
    assert found is not None
    return str(found)


def fetch_tar(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, served: Served, pin: bytes, tar: bytes | None
) -> Path:
    import hashlib

    monkeypatch.setenv("NEOAPRS_BUILD_CACHE", str(tmp_path / "cache"))
    return build.buildtool.fetch_source(
        "https://example.invalid/a.tar.gz",
        hashlib.sha256(pin).hexdigest(),
        "a.tar.gz",
        "test",
        opener=served,
        pause=served.pauses.append,
        pinned_files_sha256="" if tar is None else files_pin(build, tmp_path, tar),
    )


def test_the_same_files_in_another_tar_are_taken_by_the_files_pin(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tar = tar_bytes()
    pinned, again = gzipped(tar, 9), gzipped(tar_bytes(mtime=1_700_000_000, mode=0o664, pax=True), 1)
    found = fetch_tar(build, tmp_path, monkeypatch, Served(again), pinned, tar)
    assert found.read_bytes() == again and not Served().pauses
    assert files_pin(build, tmp_path, tar_bytes(mode=0o755)) != files_pin(build, tmp_path, tar), "the executable bit"
    path = tmp_path / "varying.tar.gz"
    seen = []
    for extra in (b"", b"x"):
        path.write_bytes(gzipped(tar_bytes(extra), 5))
        seen.append((build.buildtool.files_sha256(path, varying=("file",)), build.buildtool.files_sha256(path)))
    assert seen[0][0] == seen[1][0] and seen[0][1] != seen[1][1], "of a varying file only the name counts"


def test_the_same_tar_packed_another_way_is_taken_by_the_files_pin(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tar = tar_bytes()
    pinned, again = gzipped(tar, 9), gzipped(tar, 1)
    assert pinned != again
    found = fetch_tar(build, tmp_path, monkeypatch, Served(again), pinned, tar)
    assert found.read_bytes() == again and not Served().pauses


def test_a_tar_with_one_byte_changed_a_truncated_gzip_and_a_missing_files_pin_are_refused(
    build: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tar = tar_bytes()
    pinned = gzipped(tar, 9)
    changed = gzipped(tar_bytes(b"x"), 9)
    served = Served(changed, changed, changed)
    with pytest.raises(
        build.BuildError,
        match=r"or files SHA-256 [0-9a-f]{64}: got \d+ bytes starting with .*its files have SHA-256",
    ):
        fetch_tar(build, tmp_path, monkeypatch, served, pinned, tar)
    cut = pinned[: len(pinned) // 2]
    with pytest.raises(build.BuildError, match="not a whole .tar.gz file"):
        fetch_tar(build, tmp_path, monkeypatch, Served(cut, cut, cut), pinned, tar)
    # without a files pin only the file's own digest counts
    other = gzipped(tar, 1)
    with pytest.raises(build.BuildError, match="is not the file with SHA-256"):
        fetch_tar(build, tmp_path, monkeypatch, Served(other, other, other), pinned, None)
    assert not list((tmp_path / "cache").iterdir())


def test_files_over_the_cap_and_something_that_is_no_tar_are_no_match(build: ModuleType, tmp_path: Path) -> None:
    path = tmp_path / "big.tar.gz"
    path.write_bytes(gzipped(tar_bytes(), 9))
    assert build.buildtool.files_sha256(path, 1000) is None
    assert build.buildtool.files_sha256(path) is not None
    path.write_bytes(gzipped(b"\0" * 100_000, 9))
    assert build.buildtool.files_sha256(path) is None
