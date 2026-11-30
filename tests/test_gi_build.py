"""Tests for the build of the AppImage web window libraries (scripts/build-gi) without a compiler,
docker or the network: pins, the carried libraries, refusal of a wrong download, and the link check.
"""

import hashlib
import importlib.machinery
import importlib.util
import io
import re
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from neoaprs.desktop import gtkenv
from tests.conftest import ROOT

SCRIPT = ROOT / "scripts" / "build-gi"


@pytest.fixture(scope="module")
def build() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("build_gi", str(SCRIPT))
    spec = importlib.util.spec_from_loader("build_gi", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_pygobject_is_the_pinned_3_50_2_and_meson_a_fixed_version(build: ModuleType) -> None:
    assert (
        build.GI_VERSION == "3.50.2"
        and build.PYGOBJECT_URL.endswith("/pygobject-3.50.2.tar.gz")
        and build.PYGOBJECT_URL.startswith("https://files.pythonhosted.org/")
    )
    assert build.PYGOBJECT_SHA256 == "ece6b860aab77cb649fdfc6e88d8a83765e7a62f7ffd39a628d6e2a0d397a7ff", (
        "the digest of PyPI's file"
    )
    assert re.search(r"/meson-\d+\.\d+\.\d+-py3-none-any\.whl$", build.MESON_URL) and build.MESON_URL.startswith(
        "https://"
    )
    assert build.MESON_SHA256 == "" or build.pinned(build.MESON_SHA256), (
        "Meson's pin is a whole digest, or not there yet (and then the build refuses to run)"
    )


def test_the_build_takes_the_carried_libraries_from_gtkenv_and_the_cpython_from_the_appimages_build(
    build: ModuleType,
) -> None:
    assert build.carried_libraries() == gtkenv.LIBRARIES
    appimage = (ROOT / "scripts" / "build-appimage").read_text(encoding="utf-8")
    url, digest = build.python_pin()
    assert f'PYTHON_URL="{url}"' in appimage and f'PYTHON_SHA256="{digest}"' in appimage
    assert build.TRAY_TYPELIBS == (gtkenv.TRAY_TYPELIB,) and build.WEBKIT_TYPELIBS[0] == gtkenv.WEBKIT_TYPELIB
    assert build.tarball_name() == "gi-3.50.2-linux-x86_64.tar.gz"


def test_a_build_without_the_meson_pin_refuses_to_run(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(build, "MESON_SHA256", "")
    assert build.main(["--out", "nowhere"]) == 2 and "MESON_SHA256 is not pinned" in capsys.readouterr().err
    with pytest.raises(build.BuildError, match="no pinned SHA-256"):
        build.fetch(build.MESON_URL, "")


def test_a_download_that_is_not_the_pinned_file_is_refused_and_not_kept(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("NEOAPRS_BUILD_CACHE", str(tmp_path))
    monkeypatch.setattr(build.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(b"another file"))
    with pytest.raises(build.BuildError, match="is not the file with SHA-256"):
        build.fetch(build.PYGOBJECT_URL, build.PYGOBJECT_SHA256)
    assert list(tmp_path.iterdir()) == []
    good = b"the pinned file"
    digest = hashlib.sha256(good).hexdigest()
    monkeypatch.setattr(build.urllib.request, "urlopen", lambda request, timeout: io.BytesIO(good))
    file = build.fetch("https://example.org/a/pinned-1.0.tar.gz", digest)
    assert file == tmp_path / "pinned-1.0.tar.gz" and file.read_bytes() == good
    monkeypatch.setattr(
        build.urllib.request,
        "urlopen",
        lambda request, timeout: pytest.fail("the cached file is the pinned one: nothing is fetched"),
    )
    assert build.fetch("https://example.org/a/pinned-1.0.tar.gz", digest) == file


def test_the_link_check_refuses_what_a_desktop_with_webkitgtk_may_not_have(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    lib = tmp_path / "libayatana-appindicator3.so.1"
    gi = tmp_path / "_gi.cpython-313-x86_64-linux-gnu.so"
    names: dict[str, list[str]] = {
        lib.name: [
            "libgtk-3.so.0",
            "libgdk-3.so.0",
            "libgobject-2.0.so.0",
            "libglib-2.0.so.0",
            "libdbusmenu-gtk3.so.4",
            "libdbusmenu-glib.so.4",
            "libayatana-indicator3.so.7",
            "libc.so.6",
        ],
        gi.name: [
            "libgirepository-1.0.so.1",
            "libgobject-2.0.so.0",
            "libglib-2.0.so.0",
            "libffi.so.8",
            "libpthread.so.0",
            "libc.so.6",
        ],
    }
    monkeypatch.setattr(build, "needed", lambda path: names[path.name])
    lines = build.check_links([gi, lib], gtkenv.LIBRARIES)
    assert lines[0].startswith("_gi.cpython-313-x86_64-linux-gnu.so: libgirepository-1.0.so.1") and len(lines) == 2
    for extra in ("libwebkit2gtk-4.1.so.0", "libpython3.13.so.1.0", "libcairo-script-interpreter.so.2", "libssl.so.3"):
        names[lib.name] = [*names[lib.name], extra]
        with pytest.raises(build.BuildError, match=re.escape(extra)):
            build.check_links([gi, lib], gtkenv.LIBRARIES)
        names[lib.name].pop()


def test_readelfs_needed_lines_are_read(build: ModuleType, monkeypatch: pytest.MonkeyPatch) -> None:
    out = (
        " 0x0000000000000001 (NEEDED)             Shared library: [libgirepository-1.0.so.1]\n"
        " 0x0000000000000001 (NEEDED)             Shared library: [libc.so.6]\n"
        " 0x000000000000000e (SONAME)             Library soname: [_gi.so]\n"
    )
    calls: list[Any] = []
    monkeypatch.setattr(build, "run", lambda command, env=None: calls.append(command) or out)
    # (the path as the system writes it)
    assert build.needed(Path("/x/_gi.so")) == ["libgirepository-1.0.so.1", "libc.so.6"] and calls == [
        ["readelf", "-d", str(Path("/x/_gi.so"))]
    ]


def test_the_usage_prints() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"], check=False, capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0 and "usage: build-gi" in done.stdout
    for option in ("--docker", "--out", "--source"):
        assert option in done.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="the Docker build runs on Linux only")
def test_the_output_folder_of_the_docker_build_is_given_back_whether_the_build_ends_well_or_not(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[list[str]] = []
    monkeypatch.setattr(build.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(build, "cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(
        build.subprocess,
        "run",
        lambda command, check=False: seen.append(command) or subprocess.CompletedProcess(command, 0),
    )
    assert build.in_docker(tmp_path / "out", None) == 0
    script = seen[0][-1]
    assert re.search(r"set -e; trap 'chown -R \d+:\d+ /out' EXIT;", script) and "; chown" not in script


@pytest.mark.skipif(sys.platform == "win32", reason="the Docker build runs on Linux only")
def test_the_source_archive_already_in_the_build_cache_is_taken_where_it_is(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[list[str]] = []
    monkeypatch.setattr(build.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(build, "cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(
        build.subprocess,
        "run",
        lambda command, check=False: seen.append(command) or subprocess.CompletedProcess(command, 0),
    )
    cached = tmp_path / "cache" / "pygobject-3.50.2.tar.gz"
    cached.parent.mkdir()
    cached.write_bytes(b"the archive")
    assert build.in_docker(tmp_path / "out", cached) == 0, "the cache's own file is not copied onto itself"
    assert "--source /cache/pygobject-3.50.2.tar.gz" in seen[0][-1] and cached.read_bytes() == b"the archive"


def test_the_carried_files_come_from_an_image_pinned_by_digest_at_the_versions_of_a_dated_snapshot_of_the_archive(
    build: ModuleType,
) -> None:
    name, _, digest = build.IMAGE.partition("@sha256:")
    assert name == "ubuntu:22.04" and build.pinned(digest), "the glibc of the AppImage's floor, as Mercury's build"
    assert re.fullmatch(r"\d{8}T\d{6}Z", build.UBUNTU_SNAPSHOT)
    assert set(build.CARRIED_PACKAGES) >= {"gir1.2-webkit2-4.1", "gir1.2-javascriptcoregtk-4.1", "gir1.2-soup-3.0"}
    for package, version in build.CARRIED_PACKAGES.items():
        assert re.fullmatch(r"[0-9][\w.+~:-]*", version), f"{package} has an exact version"


@pytest.mark.skipif(sys.platform == "win32", reason="the Docker build runs on Linux only")
def test_the_container_installs_the_carried_packages_at_their_versions_from_the_archive_first_and_the_snapshot_after_it(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[list[str]] = []
    monkeypatch.setattr(build.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(build, "cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(
        build.subprocess,
        "run",
        lambda command, check=False: seen.append(command) or subprocess.CompletedProcess(command, 0),
    )
    assert build.in_docker(tmp_path / "out", None) == 0
    assert build.IMAGE in seen[0]
    script = seen[0][-1]
    source = f"https://snapshot.ubuntu.com/ubuntu/{build.UBUNTU_SNAPSHOT}"
    assert "/etc/apt/sources.list;" not in script and "> /etc/apt/sources.list " not in script, (
        "the image's own sources, the archive, stay first"
    )
    assert build.SNAPSHOT_POCKETS == ("jammy-updates", "jammy-security")
    for pocket in build.SNAPSHOT_POCKETS:
        assert f"deb {source} {pocket} main universe" in script
    assert f"deb {source} jammy main" not in script, "the release pocket never changes in the archive"
    assert "> /etc/apt/sources.list.d/snapshot.list" in script
    install = script.rsplit(f"apt-get {build.APT_NET} install", 1)[1].split(";", 1)[0].split()
    for package, version in build.CARRIED_PACKAGES.items():
        assert f"{package}={version}" in install and package not in install
    archive = script.index(f"apt-get {build.APT_NET} update -qq;")
    snapshot = script.index(f"timeout {build.SNAPSHOT_LIMIT} apt-get {build.APT_NET} update")
    assert archive < script.index(source) < snapshot < script.rindex(f"apt-get {build.APT_NET} install")
    step = script[snapshot:].split(";", 1)[0]
    assert "-o Dir::Etc::sourcelist=/etc/apt/sources.list.d/snapshot.list -o Dir::Etc::sourceparts=-" in step
    assert "-o APT::Get::List-Cleanup=0" in step, "the archive's lists are kept"
    assert "-o APT::Update::Error-Mode=any" in step, "apt 2.4 says a source it could not reach with exit 0"
    assert script[snapshot - 3 : snapshot] == "if ", "a snapshot that cannot be reached does not end the build"
    assert f"done > {build.PREFERENCES};" in script and "Pin-Priority: 1001" in script


def apt_world(tmp_path: Path, archive: dict[str, str], snapshot: dict[str, str] | None) -> dict[str, str]:
    """Fake apt-get, apt-cache and timeout on PATH: the archive has `archive`, the snapshot
    `snapshot` (None: it cannot be reached)."""
    bin_dir, state = tmp_path / "bin", tmp_path / "state"
    bin_dir.mkdir()
    state.mkdir()
    (state / "versions").write_text("".join(f"{p}|{v}\n" for p, v in archive.items()), encoding="utf-8")
    if snapshot is not None:
        (state / "snapshot").write_text("".join(f"{p}|{v}\n" for p, v in snapshot.items()), encoding="utf-8")
    scripts = {
        "apt-get": f"""#!/bin/sh
echo "$*" >> {state}/apt-get
case "$*" in *sourcelist*) [ -f {state}/snapshot ] || exit 100; cat {state}/snapshot >> {state}/versions ;; esac
""",
        "apt-cache": f"""#!/bin/sh
case "$1" in
madison) grep "^$2|" {state}/versions | sed 's/^\\([^|]*\\)|\\(.*\\)$/ \\1 | \\2 | http:\\/\\/archive/' ;;
show) echo "Package: ${{2%%=*}}"; echo "Source: src-${{2%%=*}} (1)" ;;
esac
""",
        "timeout": '#!/bin/sh\nshift\nexec "$@"\n',
    }
    for name, text in scripts.items():
        (bin_dir / name).write_text(text, encoding="utf-8")
        (bin_dir / name).chmod(0o755)
    return {"PATH": f"{bin_dir}:/usr/bin:/bin", "STATE": str(state)}


@pytest.mark.skipif(sys.platform == "win32", reason="the Docker build runs on Linux only")
@pytest.mark.parametrize("day", ["normal", "moved on", "snapshot unreachable", "moved on, snapshot unreachable"])
def test_the_snapshot_is_read_only_for_a_version_the_archive_no_longer_has(
    build: ModuleType, tmp_path: Path, day: str
) -> None:
    pins = dict(build.CARRIED_PACKAGES)
    moved = "moved on" in day
    archive = {p: ("9.9-newer" if moved and p == "gir1.2-webkit2-4.1" else v) for p, v in pins.items()}
    snapshot = None if "unreachable" in day else dict(pins)
    env = apt_world(tmp_path, archive, snapshot)
    etc = tmp_path / "etc"
    (etc / "apt.conf.d").mkdir(parents=True)
    (etc / "sources.list.d").mkdir()
    (etc / "preferences.d").mkdir()
    script = build.apt_snapshot().replace("/etc/apt/", f"{etc}/")
    done = subprocess.run(["bash", "-c", f"set -e; {script}"], capture_output=True, text=True, env=env, check=False)
    calls = Path(env["STATE"], "apt-get").read_text(encoding="utf-8").splitlines()
    assert all(call.startswith(build.APT_NET) for call in calls)
    if day == "moved on, snapshot unreachable":
        assert done.returncode == build.APT_FAILED
        wanted = f"gir1.2-webkit2-4.1={pins['gir1.2-webkit2-4.1']}"
        assert done.stderr.strip() == (
            f"build-gi: the archive does not have {wanted}, "
            f"and the snapshot {build.snapshot_source()} could not be reached"
        )
        return
    assert done.returncode == 0, done.stderr
    assert (len(calls) == 3) is moved and (etc / "sources.list.d" / "snapshot.list").exists() is moved, (
        "the archive alone while it has every pinned version"
    )
    preferences = (etc / "preferences.d" / "50-build-gi").read_text(encoding="utf-8")
    for package, version in pins.items():
        assert f"Package: src:src-{package}\nPin: version {version}\nPin-Priority: 1001\n" in preferences


@pytest.mark.parametrize("off", [False, True])
def test_the_versions_beside_the_carried_files_are_the_pinned_ones_and_another_is_refused(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, off: bool
) -> None:
    lib, doc, gi, tree = tmp_path / "lib", tmp_path / "doc", tmp_path / "gi", tmp_path / "pygobject"
    for folder in (lib / "girepository-1.0", gi, tree):
        folder.mkdir(parents=True)
    (tree / "COPYING").write_text("LGPL", encoding="utf-8")
    for name in (*gtkenv.LIBRARIES, *(f"girepository-1.0/{t}" for t in build.TRAY_TYPELIBS + build.WEBKIT_TYPELIBS)):
        (lib / name).write_bytes(b"\x7fELF")
    for package in build.CARRIED_PACKAGES:
        (doc / package).mkdir(parents=True)
        (doc / package / "copyright").write_text(f"{package} copyright", encoding="utf-8")
    versions = dict(build.CARRIED_PACKAGES) | ({"gir1.2-webkit2-4.1": "2.99.0-0ubuntu1"} if off else {})
    monkeypatch.setattr(build, "SYSTEM_LIB", lib)
    monkeypatch.setattr(build, "SYSTEM_TYPELIBS", lib / "girepository-1.0")
    monkeypatch.setattr(build, "SYSTEM_DOC", doc)
    monkeypatch.setattr(build, "dpkg_version", lambda package: versions[package])
    if off:
        with pytest.raises(build.BuildError, match=r"gir1\.2-webkit2-4\.1 is 2\.99\.0-0ubuntu1, not "):
            build.stage(gi, tree, tmp_path / "out", gtkenv.LIBRARIES)
        return
    folder = build.stage(gi, tree, tmp_path / "out", gtkenv.LIBRARIES)
    written = (folder / "NOTICES" / "VERSIONS.txt").read_text(encoding="utf-8").splitlines()
    assert f"taken from {build.IMAGE}, Ubuntu's archive as of {build.UBUNTU_SNAPSHOT}:" in written
    for package, version in build.CARRIED_PACKAGES.items():
        assert f"  {package} {version}" in written
        assert (folder / "NOTICES" / f"{package}.copyright").is_file()
    assert sorted(p.name for p in (folder / "girepository-webkit").iterdir()) == sorted(build.WEBKIT_TYPELIBS)


@pytest.mark.skipif(sys.platform == "win32", reason="the Docker build runs on Linux only")
def test_a_stalled_mirror_fails_the_container_step_in_minutes_and_it_is_tried_once_more(
    build: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen: list[list[str]] = []
    codes = [124, 0]
    monkeypatch.setattr(build.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(build, "cache_dir", lambda: tmp_path / "cache")
    monkeypatch.setattr(
        build.subprocess,
        "run",
        lambda command, check=False: seen.append(command) or subprocess.CompletedProcess(command, codes.pop(0)),
    )
    assert build.in_docker(tmp_path / "out", None) == 0 and len(seen) == 2
    script = seen[0][-1]
    options = "-o Acquire::Retries=3 -o Acquire::http::Timeout=30 -o Acquire::https::Timeout=30"
    assert script.count("apt-get ") == script.count(f"apt-get {options} ") == 4, "every apt-get carries them"
    limit = seen[0][seen[0].index(build.IMAGE) + 1 :][:3]
    assert limit[0] == "timeout" and limit[2] == build.CONTAINER_LIMIT and int(limit[2].rstrip("m")) <= 15
    assert int(build.SNAPSHOT_LIMIT.rstrip("m")) < int(build.CONTAINER_LIMIT.rstrip("m"))
    for code in (100, 137):
        codes[:] = [code, 0]
        seen.clear()
        assert build.in_docker(tmp_path / "out", None) == 0 and len(seen) == 2
    codes[:] = [100, 100]
    seen.clear()
    assert build.in_docker(tmp_path / "out", None) == 100 and len(seen) == 2, "two tries at most"
    codes[:] = [1]
    seen.clear()
    assert build.in_docker(tmp_path / "out", None) == 1 and len(seen) == 1, "a failure of the build itself once"
