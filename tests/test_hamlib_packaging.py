"""Hamlib's rigctld in every package: the release workflow builds it for every target and puts it where
neoaprs/hamlib.py looks, with its licences; the smoke check of every package starts it once on Hamlib's
Dummy rig on the loopback; CI runs tests/realrig on a built one; the support data names its version. The
scripts and workflows are read as text, the packaging scripts run only as far as their arguments."""

import importlib.machinery
import importlib.util
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from types import ModuleType

import pytest

from neoaprs import hamlib
from neoaprs.rigsetting import cat_port_setting
from neoaprs.web.supportstate import carried_programs
from tests.conftest import ROOT
from tests.support.ptyline import posix_only

WORKFLOWS = ROOT / ".github" / "workflows"
RELEASE = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
SHIPPED = ("rigctld", "COPYING", "COPYING.LIB", "LICENSE", "AUTHORS", "SOURCE.txt")
VERSION_OF_HAMLIB = """version="$(sed -n 's/^VERSION = "\\([^"]*\\)".*/\\1/p' neoaprs/hamlib.py)\""""


def load(name: str, path: Path) -> ModuleType:
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def job(workflow: str, name: str) -> str:
    """The text of one job of a workflow, from its key to the next job's."""
    return re.split(r"\n  [\w-]+:\n", workflow.split(f"\n  {name}:\n", 1)[1], maxsplit=1)[0]


def tarball(path: Path, files: dict[str, bytes]) -> Path:
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


# ---- the builds


def test_every_linux_target_builds_rigctld_in_the_oldest_system_and_the_linux_packages_wait_for_it() -> None:
    built = job(RELEASE, "hamlib")
    assert (
        "arch: amd64\n            runner: ubuntu-26.04" in built
        and "arch: arm64\n            runner: ubuntu-24.04-arm" in built
        and "container: ubuntu:22.04" in built
    ), "glibc 2.35, the floor of the AppImage and the .deb, on each architecture's own runner"
    assert "build-essential pkg-config python3 ca-certificates" in built, (
        "the configure script asks for g++ and pkg-config"
    )
    assert (
        built.index("apt-get install")
        < built.index("actions/checkout")
        < built.index("python3 scripts/build-hamlib --tar --out dist-hamlib")
        < built.index("dist-hamlib/hamlib/rigctld --version")
        < built.index("upload-artifact")
    )
    assert "name: hamlib-${{ matrix.arch }}" in built and "path: dist-hamlib/hamlib-*-linux-*.tar.gz" in built
    for linux in ("appimage", "deb"):
        assert re.search(r"needs: \[[^\]]*\bhamlib\b[^\]]*\]", job(RELEASE, linux)), linux
    assert "name: hamlib-amd64" in job(RELEASE, "appimage") and (
        "--hamlib dist-hamlib/hamlib-*-linux-x86_64.tar.gz" in job(RELEASE, "appimage")
    )
    assert "name: hamlib-${{ matrix.arch }}" in job(RELEASE, "deb") and (
        "--hamlib dist-hamlib/hamlib-*-linux-*.tar.gz" in job(RELEASE, "deb")
    )
    pattern = re.search(r'pattern: "\{([^}]+)\}"', RELEASE)
    assert pattern and "hamlib" not in pattern.group(1), "the tarballs are build material, not files of the release"


def test_windows_gets_rigctld_cross_built_as_mercury_and_direwolf_are() -> None:
    built = job(RELEASE, "hamlib-windows")
    assert "runs-on: ubuntu-26.04" in built and "container: debian:trixie" in built
    assert "pkg-config" in built and "g++-mingw-w64-x86-64" in built and "gcc-mingw-w64-x86-64" in built
    assert (
        built.index("apt-get install")
        < built.index("python3 scripts/build-hamlib --windows --tar --out dist-hamlib-windows")
        < built.index("file dist-hamlib-windows/hamlib/rigctld.exe")
        < built.index("upload-artifact")
    )
    assert all(name in built for name in ("rigctld.exe", *SHIPPED[1:])) and (
        '[ "$(ls dist-hamlib-windows/hamlib | wc -l)" = 6 ]' in built
    ), "one program and its licences: no DLL beside it"
    assert re.search(r"needs: \[[^\]]*\bhamlib-windows\b[^\]]*\]", job(RELEASE, "windows"))


def test_the_mac_builds_rigctld_on_its_own_runner_for_the_apps_macos_and_the_app_carries_it() -> None:
    macos = job(RELEASE, "macos")
    steps = macos.split("steps:", 1)[1]
    assert (
        steps.index('"$python" scripts/build-hamlib --tar --out dist-hamlib')
        < steps.index("--hamlib dist-hamlib/hamlib-*-macos-arm64.tar.gz")
        < steps.index("scripts/smoke-macos-app dist-macos")
    )
    assert "--no-hamlib" not in macos and "LC_BUILD_VERSION" in macos, "the deployment target it was built for, said"
    build = (ROOT / "scripts" / "build-hamlib").read_text(encoding="utf-8")
    app = (ROOT / "scripts" / "build-macos-app").read_text(encoding="utf-8")
    floor = re.search(r'^MIN_OS="([\d.]+)"', app, re.M)
    assert floor and f'MACOS_MIN = "{floor.group(1)}"' in build, "rigctld runs on the oldest macOS the app runs on"


# ---- the packages


@posix_only
@pytest.mark.parametrize(
    ("script", "tools", "args", "machine"),
    [
        ("build-deb", "$app/tools", ("--arch", "amd64", "--no-mercury", "--no-direwolf"), "linux-x86_64"),
        ("build-appimage", "$app/usr/tools", ("--no-mercury", "--no-direwolf"), "linux-x86_64"),
        ("build-macos-app", "$res/tools", ("--no-mercury",), "macos-arm64"),
    ],
)
def test_every_package_carries_rigctld_with_its_licences_where_neoaprs_looks_and_a_build_must_say_whether_it_does(
    script: str, tools: str, args: tuple[str, ...], machine: str, tmp_path: Path
) -> None:
    text = (ROOT / "scripts" / script).read_text(encoding="utf-8")
    assert f'tar -xzf "$hamlib" -C "{tools}"' in text, "the folder neoaprs/bundled.py names: <sys.prefix>/tools"
    assert f"for needed in {' '.join(SHIPPED)}; do" in text

    def run(*more: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["bash", str(ROOT / "scripts" / script), *args, *more, "--out", str(tmp_path / "out")],
            capture_output=True,
            text=True,
            timeout=30,
        )

    refused = run()
    assert refused.returncode == 2 and "--hamlib TARBALL" in refused.stderr and "--no-hamlib" in refused.stderr, (
        "a release can never silently lack rigctld"
    )
    other = tmp_path / f"hamlib-{hamlib.VERSION}-windows-x86_64.tar.gz"
    other.write_bytes(b"")
    wrong = run("--hamlib", str(other))
    assert wrong.returncode == 2 and machine in wrong.stderr, "a program for another system or machine"
    right = tmp_path / f"hamlib-{hamlib.VERSION}-{machine}.tar.gz"
    right.write_bytes(b"")
    assert run("--hamlib", str(right), "--no-hamlib").returncode == 2


def test_the_windows_app_takes_rigctld_with_its_licences_and_nothing_that_is_not_the_pinned_build(
    tmp_path: Path,
) -> None:
    bundle = load("bundle_tool", ROOT / "packaging" / "windows" / "bundle_tool.py")
    build = load("build_hamlib", ROOT / "scripts" / "build-hamlib")
    tool = bundle.TOOLS["hamlib"]
    assert tool.program == "rigctld.exe" and bundle.tarball_name(tool) == build.tarball_name(system="win32")
    files = {
        "hamlib/rigctld.exe": b"MZ program",
        "hamlib/SOURCE.txt": build.source_offer(True).encode(),
        **{f"hamlib/{name}": b"text" for name in SHIPPED[1:-1]},
    }
    archive = tarball(tmp_path / bundle.tarball_name(tool), files)
    assert bundle.main(["hamlib", str(tmp_path / "NeoAPRS"), str(archive)]) == 0, "it needs no other program"
    folder = tmp_path / "NeoAPRS" / "bin" / "hamlib"
    assert sorted(p.name for p in folder.iterdir()) == sorted(["rigctld.exe", *SHIPPED[1:]])
    for number, (name, data, message) in enumerate(
        (
            ("hamlib/libhamlib-4.dll", b"MZ", "not a file the app takes"),
            ("hamlib/rigctl.exe", b"MZ", "not a file the app takes"),
            ("hamlib/rigctld.exe", b"\x7fELF", "not a program for Windows"),
            ("hamlib/SOURCE.txt", b"Hamlib 0.0.1: rigctld", "not a Hamlib built from the pinned source"),
        )
    ):
        (tmp_path / str(number)).mkdir()
        bad = tarball(tmp_path / str(number) / bundle.tarball_name(tool), {**files, name: data})
        with pytest.raises(SystemExit, match=message):
            bundle.unpack(tool, bad, tmp_path / f"out-{number}")
        assert not (tmp_path / f"out-{number}").exists()
    (tmp_path / "m").mkdir()
    lacking = {k: v for k, v in files.items() if k != "hamlib/COPYING.LIB"}
    with pytest.raises(SystemExit, match="COPYING.LIB"):
        bundle.unpack(tool, tarball(tmp_path / "m" / bundle.tarball_name(tool), lacking), tmp_path / "out-m")


def test_the_windows_job_puts_rigctld_in_and_checks_it_before_and_after_the_installer() -> None:
    windows = job(RELEASE, "windows")
    bundle = "packaging/windows/bundle_tool.py hamlib dist/NeoAPRS dist-hamlib/hamlib-*-windows-x86_64.tar.gz"
    assert (
        windows.index("name: hamlib-windows")
        < windows.index(bundle)
        < windows.index('smoke_hamlib.py dist/NeoAPRS/bin/hamlib/rigctld.exe "$version"')
        < windows.index("doctor --data")
        < windows.index("Smoke test of the app folder")
        < windows.index("Inno Setup")
    )
    assert "controlled by NeoAPRS's rigctld as Yaesu FTDX-101D on COM250" in windows, "the frozen app finds it"
    installed = windows.split("Install silently, as a user without administrator rights", 1)[1]
    assert "'bin\\hamlib\\rigctld.exe', 'bin\\hamlib\\COPYING'" in installed.split("foreach ($l in", 1)[0]
    assert (
        'smoke_hamlib.py "$LOCALAPPDATA\\\\Programs\\\\NeoAPRS\\\\bin\\\\hamlib\\\\rigctld.exe" "$version"' in installed
    )
    assert (
        "bundle_tool.py hamlib dist-e2e/NeoAPRS dist-hamlib/hamlib-*-windows-x86_64.tar.gz"
        in windows.split("--workpath ../../build-e2e neoaprs.spec", 1)[1].split("neoaprs.exe --version", 1)[0]
    ), "the next version of the update test carries it too"
    installer = (ROOT / "packaging" / "windows" / "neoaprs.iss").read_text(encoding="utf-8")
    assert 'Type: filesandordirs; Name: "{app}\\bin\\hamlib"' in installer, "an update leaves no file of an older one"


def test_the_deb_runs_rigctld_installed_on_a_bare_debian_and_in_the_container_image() -> None:
    deb = job(RELEASE, "deb")
    installed = deb.split("Install it with apt", 1)[1].split("\n      - name:", 1)[0]
    assert (
        'smoke_hamlib.py /opt/neoaprs/tools/hamlib/rigctld "$hamlib_version"' in installed
        and 'hamlib.find(); assert found == ["/opt/neoaprs/tools/hamlib/rigctld"]' in installed
    ), "NeoAPRS finds the program where it looks: <sys.prefix>/tools/hamlib"
    docker = deb.split("docker run", 1)[1].split("\n      - name:", 1)[0]
    assert 'ldd "$rig"' in docker and '/checks/smoke_hamlib.py "$rig" "$HAMLIB_VERSION"' in docker
    image = deb.split("The container image of this package", 1)[1].split("\n      - ", 1)[0]
    assert (
        "docker build" in image
        and 'scripts/check-container neoaprs-check "$version"' in image
        and "--no-modems" not in image
        and "docker push" not in image
        and "docker login" not in image
    )
    check = (ROOT / "scripts" / "check-container").read_text(encoding="utf-8")
    assert '/checks/smoke_hamlib.py /opt/neoaprs/tools/hamlib/rigctld "$HAMLIB_VERSION"' in check
    assert "/opt/neoaprs/tools/hamlib/rigctld; do" in check, "and needs no library the image lacks"
    copyright = (ROOT / "packaging" / "deb" / "copyright").read_text(encoding="utf-8")
    stanza = copyright.split("Files: opt/neoaprs/tools/hamlib/*\n", 1)[1].split("\n\n", 1)[0]
    assert "GPL-2.0-or-later and LGPL-2.1-or-later" in stanza and "SOURCE.txt" in stanza and "COPYING.LIB" in stanza


def test_the_appimage_and_the_mac_app_are_smoke_tested_with_their_rigctld() -> None:
    for script, folder in (("smoke-appimage", "usr/tools/hamlib"), ("smoke-macos-app", "tools/hamlib")):
        smoke = (ROOT / "scripts" / script).read_text(encoding="utf-8")
        assert (
            "--no-hamlib) with_hamlib=0" in smoke
            and folder in smoke
            and 'packaging/windows/smoke_hamlib.py" "$folder/rigctld" "$wanted"' in smoke
            and "controlled by NeoAPRS's rigctld as Yaesu FTDX-101D: the CAT port" in smoke
        ), script
    assert "--no-hamlib" not in job(RELEASE, "appimage") and "--no-hamlib" not in job(RELEASE, "macos")


def test_every_smoke_check_sets_a_cat_port_the_setting_takes_and_no_computer_has() -> None:
    texts = [
        (ROOT / "scripts" / script).read_text(encoding="utf-8") for script in ("smoke-appimage", "smoke-macos-app")
    ]
    ports = [port for text in [*texts, RELEASE] for port in re.findall(r"set radio/1/rig_port (\S+)", text)]
    assert len(ports) == 3, ports
    for port in ports:
        assert cat_port_setting(port) == port
        assert port in ("/dev/ttyNEOAPRS-SMOKE", "COM250"), "a name no device has"
    for text in texts:
        assert "the CAT port /dev/ttyNEOAPRS-SMOKE is not there" in text, "the doctor got past the rigctld it found"


# ---- the smoke check of a packaged rigctld

FAKE = """#!{python}
import socket, sys
args = sys.argv[1:]
if args == ["--version"]:
    print("rigctld Hamlib {version} 2026-11-01T00:00:00Z SHA=0")
    sys.exit(0)
assert args[:2] == ["-m", "1"] and "-r" not in args and "-p" not in args and "-P" not in args, args
host = "0.0.0.0" if "{everywhere}" == "yes" else args[args.index("-T") + 1]
listener = socket.socket()
listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
listener.bind((host, int(args[args.index("-t") + 1])))
listener.listen()
while True:
    link, _ = listener.accept()
    link.recv(64)
    link.sendall(b"{dial}\\n")
    link.close()
"""


def fake_rigctld(
    folder: Path, version: str = hamlib.VERSION, everywhere: bool = False, dial: str = "145000000"
) -> Path:
    program = folder / "rigctld"
    program.write_text(
        FAKE.format(python=sys.executable, version=version, everywhere="yes" if everywhere else "no", dial=dial),
        encoding="utf-8",
    )
    program.chmod(0o755)
    return program


@pytest.fixture
def smoke(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    module = load("smoke_hamlib", ROOT / "packaging" / "windows" / "smoke_hamlib.py")
    monkeypatch.setattr(module, "own_addresses", set)  # the tests reach nothing but the loopback
    return module


@posix_only
@pytest.mark.slow("starts a stand-in rigctld three times")
def test_the_smoke_check_asks_the_version_starts_the_dummy_rig_on_the_loopback_and_ends_it_by_its_handle(
    smoke: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    program = fake_rigctld(tmp_path)
    assert smoke.main([str(program), hamlib.VERSION]) == 0
    with pytest.raises(SystemExit, match="not Hamlib 9.9.9"):
        smoke.main([str(program), "9.9.9"])
    with pytest.raises(SystemExit, match="gave no dial"):
        smoke.check_dummy(fake_rigctld(tmp_path, dial="RPRT -11"))
    if sys.platform.startswith("linux"):  # all of 127/8 is the loopback there: a stand-in for another address
        monkeypatch.setattr(smoke, "own_addresses", lambda: {"127.0.0.2"})
        with pytest.raises(SystemExit, match="answers on"):
            smoke.check_dummy(fake_rigctld(tmp_path, everywhere=True))
    assert smoke.main([str(tmp_path / "gone"), hamlib.VERSION]) == 1


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the table of /proc/net")
@pytest.mark.slow("starts a stand-in rigctld")
def test_the_smoke_check_on_a_computer_with_no_other_address_reads_the_socket_table(
    smoke: ModuleType, tmp_path: Path
) -> None:
    with pytest.raises(SystemExit, match=r"listens on \['0.0.0.0'\]"):
        smoke.check_dummy(fake_rigctld(tmp_path, everywhere=True))
    assert smoke._kernel_address("0100007F") == "127.0.0.1"
    assert smoke._kernel_address("00000000000000000000000001000000") == "::1"


def test_the_smoke_check_gives_rigctld_no_device() -> None:
    source = (ROOT / "packaging" / "windows" / "smoke_hamlib.py").read_text(encoding="utf-8")
    argv = re.search(r"\[str\(program\), \"-m\", DUMMY, [^\]]*\]", source)
    assert argv and argv.group(0) == '[str(program), "-m", DUMMY, "-T", LOOPBACK, "-t", str(port)]'
    assert 'DUMMY = "1"' in source and 'LOOPBACK = "127.0.0.1"' in source


# ---- CI


def test_ci_builds_the_pin_checks_the_model_list_and_runs_the_realrig_tests_where_a_rigctld_is_built() -> None:
    rig = job((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"), "rig")
    assert (
        rig.index("build-essential pkg-config")
        < rig.index("uv run scripts/build-hamlib --install")
        < rig.index("rigctld --version")
        < rig.index("uv run scripts/gen-rigmodels --program .venv/tools/hamlib/rigctld --check")
        < rig.index("pytest -v -p no:randomly -m realrig tests/realrig")
    )
    assert "path: .venv/tools/hamlib" in rig and (
        "hashFiles('scripts/build-hamlib', 'scripts/buildtool.py', 'neoaprs/hamlib.py')" in rig
    ), "kept while what the build reads stays the same"
    realmodems = (WORKFLOWS / "realmodems.yml").read_text(encoding="utf-8")
    assert "python3 scripts/build-hamlib --windows --out modems" in job(realmodems, "windows-builds")
    assert 'smoke_hamlib.py "$RUNNER_TEMP/modems/hamlib/rigctld.exe" "$version"' in job(realmodems, "windows")
    container = job((WORKFLOWS / "ci.yml").read_text(encoding="utf-8"), "container")
    assert "--no-mercury --no-direwolf --no-hamlib" in container and "--no-modems" in container


def test_no_workflow_gives_rigctld_a_device() -> None:
    for path in WORKFLOWS.glob("*.yml"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if "rigctld" in line and not line.lstrip().startswith("#"):
                assert not re.search(r"rigctld(\.exe)?\"? .*(?<!\w)-(r|p|P)\s", line), f"{path.name}: {line.strip()}"


# ---- the support data


def test_the_support_data_names_the_version_of_each_carried_program_and_whether_it_is_there(tmp_path: Path) -> None:
    (tmp_path / "hamlib").mkdir()
    program = hamlib.expected_program(tmp_path)
    program.write_bytes(b"")
    found = carried_programs(tmp_path)
    assert set(found) == {"mercury", "direwolf", "hamlib"}
    assert found["hamlib"] == {"version": hamlib.VERSION, "program": str(program), "shipped": True}
    assert found["mercury"]["shipped"] is False and found["direwolf"]["shipped"] is False
    state = (ROOT / "neoaprs" / "web" / "supportstate.py").read_text(encoding="utf-8")
    assert '"programs": carried_programs(),' in state, "state.json of the running daemon has them"
