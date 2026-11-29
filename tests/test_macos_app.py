"""NeoAPRS as a macOS app as far as a Linux machine can see it: the bundle layout rule, the launcher
built and run against this machine's Python, the icon made from the Windows one and the Qt layout
pruning.
"""

import importlib.machinery
import importlib.util
import site
import json
import os
import plistlib
import re
import shutil
import struct
import subprocess
import sys
import sysconfig
import types
from pathlib import Path

import pytest

from neoaprs import bundled
from tests.conftest import ROOT
from tests.support.ptyline import posix_only

pytestmark = posix_only

BUILD = ROOT / "scripts" / "build-macos-app"
SMOKE = ROOT / "scripts" / "smoke-macos-app"
PACKAGING = ROOT / "packaging" / "macos"
LANGUAGES = re.findall(
    r'code: "([a-zA-Z-]+)"', (ROOT / "ui" / "src" / "i18n" / "locales.ts").read_text(encoding="utf-8")
)


def load(path: Path, name: str) -> types.ModuleType:
    # A script without .py gets no loader by itself
    spec = importlib.util.spec_from_file_location(
        name, path, loader=importlib.machinery.SourceFileLoader(name, str(path))
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_shipped_programs_are_in_tools_of_the_apps_resources_by_the_one_rule(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    resources = tmp_path / "Applications" / "NeoAPRS.app" / "Contents" / "Resources"
    monkeypatch.setattr(sys, "prefix", str(resources))
    monkeypatch.delattr(sys, "frozen", raising=False)
    assert bundled.tools_dir() == resources / "tools"
    assert "macOS app" in (bundled.__doc__ or "") and "Contents/Resources/tools/" in (bundled.__doc__ or "")


# ---- the launcher


def compiler() -> list[str] | None:
    """How to build the launcher against this machine's Python, or None where it cannot be (no C
    compiler, no shared libpython, no headers)."""
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    include = sysconfig.get_paths()["include"]
    libdir = sysconfig.get_config_var("LIBDIR") or ""
    shared = sysconfig.get_config_var("LDLIBRARY") or ""
    if (
        not cc
        or not Path(include, "Python.h").is_file()
        or not shared.endswith((".so", ".dylib"))
        or not Path(libdir, shared).is_file()
    ):
        return None
    name = re.sub(r"^lib|\.(so|dylib)$", "", shared)
    # The source before the libraries: GNU ld reads them in order
    return [
        cc,
        "-O2",
        "-Wall",
        f"-I{include}",
        str(PACKAGING / "launcher.c"),
        f"-L{libdir}",
        f"-l{name}",
        f"-Wl,-rpath,{libdir}",
    ]


def fake_bundle(tmp_path: Path) -> Path:
    """NeoAPRS.app with Contents/Resources laid out as this machine's Python (its standard library
    linked in, a made-up `neoaprs` package in site-packages that prints what it sees), and the
    launcher built in Contents/MacOS."""
    app = tmp_path / "NeoAPRS.app"
    resources = app / "Contents" / "Resources"
    lib = resources / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}"
    lib.mkdir(parents=True)
    for entry in Path(sysconfig.get_paths()["stdlib"]).iterdir():
        if entry.name != "site-packages":
            (lib / entry.name).symlink_to(entry)
    package = lib / "site-packages" / "neoaprs"
    package.mkdir(parents=True)
    # A distribution's Python may read dist-packages instead of site-packages: the same folder under
    # every name this one looks in
    for folder in site.getsitepackages([str(resources)]):
        if Path(folder) != package.parent and not Path(folder).exists():
            Path(folder).parent.mkdir(parents=True, exist_ok=True)
            Path(folder).symlink_to(package.parent)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "__main__.py").write_text(
        "import json, os, sys\n"
        "try:\n    import planted\n    planted_seen = True\nexcept ImportError:\n    planted_seen = False\n"
        "print(json.dumps({'argv': sys.argv[1:], 'executable': sys.executable, 'prefix': sys.prefix, 'isolated': sys.flags.isolated, 'no_site': sys.flags.no_user_site, 'safe_path': sys.flags.safe_path,"
        " 'no_bytecode': sys.dont_write_bytecode, 'planted': planted_seen, 'cwd_on_path': os.getcwd() in sys.path or '' in sys.path}))\n",
        encoding="utf-8",
    )
    (resources / "bin").mkdir()
    (resources / "bin" / "python3.13").symlink_to(sys.executable)
    (app / "Contents" / "MacOS").mkdir()
    (app / "Contents" / "Info.plist").write_text("<plist/>", encoding="utf-8")
    command = compiler()
    assert command is not None
    subprocess.run(
        [*command, "-o", str(app / "Contents" / "MacOS" / "NeoAPRS")],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return app


@pytest.mark.skipif(
    compiler() is None or sys.version_info[:2] != (3, 13),
    reason="needs a C compiler and the shared library and headers of this Python 3.13",
)
def test_the_launcher_runs_the_neoaprs_module_of_the_resources_python_isolated_with_app_as_the_default_argument(
    tmp_path: Path,
) -> None:
    app = fake_bundle(tmp_path)
    planted = tmp_path / "planted"
    planted.mkdir()
    (planted / "planted.py").write_text("", encoding="utf-8")
    (tmp_path / "planted.py").write_text("", encoding="utf-8")  # (in the current folder too)
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    env["PYTHONPATH"] = str(planted)

    def run(*args: str) -> dict[str, object]:
        done = subprocess.run(
            [str(app / "Contents" / "MacOS" / "NeoAPRS"), *args],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=tmp_path,
            env=env,
        )
        assert done.returncode == 0, done.stderr
        return dict(json.loads(done.stdout.strip().splitlines()[-1]))

    seen = run()
    assert seen["argv"] == ["app"], "no arguments start the desktop app, as the AppImage's AppRun does"
    assert seen["executable"] == str(app / "Contents" / "Resources" / "bin" / "python3.13"), (
        "what NeoAPRS starts with sys.executable is the plain Python of the bundle"
    )
    assert seen["prefix"] == str(app / "Contents" / "Resources"), (
        "the Python's prefix is Resources, where tools/ is (neoaprs/bundled.py)"
    )
    assert seen["isolated"] == 1 and seen["no_site"] == 1 and seen["safe_path"] == 1 and seen["no_bytecode"] is True
    assert seen["planted"] is False and seen["cwd_on_path"] is False, (
        "nothing of the environment or the current folder reaches the app's Python"
    )
    assert run("doctor")["argv"] == ["doctor"]
    assert run("--data", "a b", "--web-port", "0")["argv"] == ["--data", "a b", "--web-port", "0"]
    assert run("--version")["argv"] == ["--version"], "--version is NeoAPRS's, not Python's"


def test_the_launcher_names_the_python_inside_the_bundle_and_runs_the_package() -> None:
    source = (PACKAGING / "launcher.c").read_text(encoding="utf-8")
    assert (
        '#define PYTHON "bin/python3.13"' in source
        and '"/Resources"' in source
        and '"-m"' in source
        and '"neoaprs"' in source
        and '"app"' in source
    )
    assert (
        "PyConfig_InitIsolatedConfig" in source
        and "config.write_bytecode = 0" in source
        and "config.install_signal_handlers = 1" in source
    )
    assert "@executable_path/../Resources/lib" in (BUILD.read_text(encoding="utf-8")), (
        "the build links the launcher to the Python's own libpython through the bundle"
    )


# ---- the icon


def test_the_icns_holds_the_png_frames_of_the_windows_icon_under_the_types_of_their_sizes(tmp_path: Path) -> None:
    module = load(PACKAGING / "make_icns.py", "make_icns")
    frames = module.png_frames((ROOT / "neoaprs" / "desktop" / "icon.ico").read_bytes())
    assert {16, 32, 128, 256} <= set(frames) and all(data.startswith(b"\x89PNG") for data in frames.values())
    data = module.icns(frames)
    assert data[:4] == b"icns" and struct.unpack(">I", data[4:8])[0] == len(data)
    entries: dict[str, bytes] = {}
    at = 8
    while at < len(data):
        kind, length = data[at : at + 4].decode("ascii"), struct.unpack(">I", data[at + 4 : at + 8])[0]
        entries[kind] = data[at + 8 : at + length]
        at += length
    assert {"icp4", "icp5", "ic11", "ic07", "ic08", "ic13"} <= set(entries), entries.keys()
    assert entries["ic13"] == entries["ic08"] == frames[256] and entries["ic11"] == entries["icp5"] == frames[32], (
        "a frame doubles as the Retina one of half its size"
    )
    out = tmp_path / "NeoAPRS.icns"
    done = subprocess.run(
        [
            sys.executable,
            "-I",
            str(PACKAGING / "make_icns.py"),
            str(ROOT / "neoaprs" / "desktop" / "icon.ico"),
            str(out),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert done.returncode == 0 and out.read_bytes() == data and "256 px" in done.stdout
    with pytest.raises(ValueError):
        module.icns({})


# ---- the pruning of Qt as the macOS wheels lay it out


def mach_o(*names: str) -> bytes:
    return b"\xcf\xfa\xed\xfe" + b"".join(
        f"@rpath/{n}/Versions/A/{n.removesuffix('.framework')}\0".encode()
        if n.endswith(".framework")
        else f"@rpath/{n}\0".encode()
        for n in names
    )


def mac_tree(tmp_path: Path) -> Path:
    """Contents/Resources as the build has it before the pruning: a Python with the folders the
    pruning drops, and PyObjC with its tests and debug symbols."""
    res = tmp_path / "Resources"
    lib = res / "lib" / "python3.13"
    site = lib / "site-packages"
    for leaf in (
        "test",
        "idlelib",
        "tkinter",
        "encodings",
        "lib-dynload",
        "site-packages/pip",
        "site-packages/pip-26.2.2.dist-info",
    ):
        (lib / leaf).mkdir(parents=True)
    (lib / "os.py").write_text("", encoding="utf-8")
    (lib / "lib-dynload" / "_tkinter.cpython-313-darwin.so").write_bytes(b"x")
    for leaf in ("include/python3.13", "share/man", "lib/tcl9.0", "lib/tk9.0", "bin"):
        (res / leaf).mkdir(parents=True)
    (res / "lib" / "libtcl9.0.dylib").write_bytes(b"x")
    (res / "lib" / "libpython3.13.dylib").write_bytes(b"x")
    (res / "bin" / "python3.13-config").write_text("", encoding="utf-8")
    # What bleak brings on macOS: PyObjC, with its own tests and debug symbols
    for folder in ("objc/_objc.cpython-313-darwin.so.dSYM/Contents/Resources/DWARF", "PyObjCTest", "CoreBluetooth"):
        (site / folder).mkdir(parents=True)
    (site / "objc" / "_objc.cpython-313-darwin.so").write_bytes(mach_o())
    (
        site
        / "objc"
        / "_objc.cpython-313-darwin.so.dSYM"
        / "Contents"
        / "Resources"
        / "DWARF"
        / "_objc.cpython-313-darwin.so"
    ).write_bytes(b"x")
    (site / "PyObjCTest" / "testbndl2.cpython-313-darwin.so").write_bytes(b"x")
    (site / "CoreBluetooth" / "__init__.py").write_text("", encoding="utf-8")
    return res


def test_the_macos_pruning_takes_pythons_spare_parts_and_pyobjcs_tests_and_keeps_what_runs(
    tmp_path: Path,
) -> None:
    res = mac_tree(tmp_path)
    done = subprocess.run(
        [sys.executable, "-I", str(ROOT / "packaging" / "appimage" / "prune.py"), "--macos", str(res)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    lib = res / "lib" / "python3.13"
    assert (
        (lib / "os.py").is_file()
        and (lib / "encodings").is_dir()
        and (lib / "lib-dynload").is_dir()
        and (res / "lib" / "libpython3.13.dylib").is_file()
    )
    for gone in ("test", "idlelib", "tkinter", "site-packages/pip", "lib-dynload/_tkinter.cpython-313-darwin.so"):
        assert not (lib / gone).exists(), gone
    for gone in ("include", "share", "lib/tcl9.0", "lib/tk9.0", "lib/libtcl9.0.dylib", "bin/python3.13-config"):
        assert not (res / gone).exists(), gone
    site = lib / "site-packages"
    assert (site / "objc" / "_objc.cpython-313-darwin.so").is_file() and (
        site / "CoreBluetooth" / "__init__.py"
    ).is_file(), "PyObjC itself stays: Bluetooth LE needs it"
    assert not (site / "PyObjCTest").exists() and not list(site.rglob("*.dSYM")), (
        "its own tests and its debug symbols go"
    )


# ---- what is signed by itself


def test_the_sign_list_is_every_mach_o_file_but_the_programs_of_bundles(tmp_path: Path) -> None:
    module = load(PACKAGING / "sign_list.py", "sign_list")
    app = tmp_path / "NeoAPRS.app"
    res = app / "Contents" / "Resources"
    files = {
        "Contents/MacOS/NeoAPRS": True,
        "Contents/Resources/bin/python3.13": True,
        "Contents/Resources/lib/libpython3.13.dylib": True,
        "Contents/Resources/lib/python3.13/lib-dynload/_ssl.cpython-313-darwin.so": True,
        "Contents/Resources/lib/python3.13/site-packages/objc/_objc.cpython-313-darwin.so": True,
        "Contents/Resources/lib/python3.13/site-packages/PIL/_imaging.cpython-313-darwin.so": True,
        "Contents/Resources/lib/python3.13/site-packages/PIL/.dylibs/Foo.framework/Versions/A/Foo": True,
        "Contents/Resources/lib/python3.13/site-packages/PIL/.dylibs/Foo.framework/Versions/A/Resources/Info.plist": False,
        "Contents/Resources/tools/mercury/mercury": True,
        "Contents/Resources/lib/python3.13/os.py": False,
        "Contents/Info.plist": False,
    }
    for name, is_mach_o in files.items():
        path = app / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((b"\xcf\xfa\xed\xfe" if is_mach_o else b"text") + b"\0" * 8)
    (res / "lib" / "python3.13" / "site-packages" / "PIL" / ".dylibs" / "Foo.framework" / "Foo").symlink_to(
        Path("Versions") / "A" / "Foo"
    )
    (res / "tools" / "mercury" / "mercury").write_bytes(b"\xca\xfe\xba\xbe" + b"\0" * 8)  # (a universal file)
    listed = [str(p.relative_to(app)) for p in module.sign_list(app)]
    assert listed == sorted(
        [
            "Contents/Resources/bin/python3.13",
            "Contents/Resources/lib/libpython3.13.dylib",
            "Contents/Resources/lib/python3.13/lib-dynload/_ssl.cpython-313-darwin.so",
            "Contents/Resources/lib/python3.13/site-packages/PIL/_imaging.cpython-313-darwin.so",
            "Contents/Resources/lib/python3.13/site-packages/objc/_objc.cpython-313-darwin.so",
            "Contents/Resources/tools/mercury/mercury",
        ]
    ), (
        "not the launcher, not a framework's library (each is signed with its bundle), not a link, not a file that is no Mach-O"
    )
    done = subprocess.run(
        [sys.executable, "-I", str(PACKAGING / "sign_list.py"), str(app)], capture_output=True, text=True, timeout=30
    )
    assert done.returncode == 0 and done.stdout.splitlines() == [str(app / p) for p in listed]


# ---- the build and smoke scripts, the bundle's files


def build(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["bash", str(BUILD), *args], capture_output=True, text=True, timeout=30)


def test_a_build_without_mercury_must_say_so_and_the_tarball_must_be_the_macs(tmp_path: Path) -> None:
    refused = build("--out", str(tmp_path / "out"))
    assert refused.returncode == 2 and "--mercury TARBALL" in refused.stderr and "--no-mercury" in refused.stderr, (
        "a release can never silently lack Mercury"
    )
    tarball = tmp_path / "mercury-1.9.26-macos-arm64.tar.gz"
    tarball.write_bytes(b"")
    both = build("--mercury", str(tarball), "--no-mercury")
    assert both.returncode == 2 and "exclude each other" in both.stderr
    linux = tmp_path / "mercury-1.9.26-linux-aarch64.tar.gz"
    linux.write_bytes(b"")
    wrong = build("--mercury", str(linux))
    assert wrong.returncode == 2 and "macos-arm64" in wrong.stderr, "the program is for the machine the app is for"
    assert build("--mercury", str(tmp_path / "gone.tar.gz")).returncode == 2
    if sys.platform != "darwin":
        elsewhere = build("--mercury", str(tarball), "--no-hamlib")
        assert elsewhere.returncode == 1 and "macOS" in elsewhere.stderr, (
            "the arguments are read before the machine is looked at"
        )


def test_the_python_of_the_app_is_pinned_by_version_and_digest_and_the_floor_is_the_one_mercury_is_built_for() -> None:
    script = BUILD.read_text(encoding="utf-8")
    url = re.search(r'^PYTHON_URL="([^"]+)"', script, re.M)
    digest = re.search(r'^PYTHON_SHA256="([0-9a-f]{64})"', script, re.M)
    assert (
        url
        and digest
        and "aarch64-apple-darwin" in url.group(1)
        and url.group(1).startswith("https://github.com/astral-sh/python-build-standalone/releases/download/")
        and "/latest/" not in url.group(1)
    )
    appimage = (ROOT / "scripts" / "build-appimage").read_text(encoding="utf-8")
    assert re.search(r"/download/(\d+)/", url.group(1)).group(1) == re.search(
        r'PYTHON_URL="[^"]*/download/(\d+)/', appimage
    ).group(1), "the same release of python-build-standalone as the AppImage"  # type: ignore[union-attr]
    assert not re.search(r"^MERCURY\w*_URL=", script, re.M), "no download was added: the tarball comes in"
    floor = re.search(r'^MIN_OS="([0-9.]+)"', script, re.M)
    mercury = re.search(
        r'^MACOS_MIN = "([0-9.]+)"', (ROOT / "scripts" / "build-mercury").read_text(encoding="utf-8"), re.M
    )
    assert floor and mercury and floor.group(1) == mercury.group(1) == "14.0", "said once in each script"
    assert "arm64.dmg" in script and 'uname -s)-$(uname -m)" = Darwin-arm64' in script


def test_the_build_lays_the_bundle_out_as_the_launcher_and_the_one_rule_expect() -> None:
    script = BUILD.read_text(encoding="utf-8")
    assert 'res="$contents/Resources"' in script and 'mv "$work/python" "$res"' in script, (
        "the Python's prefix is Contents/Resources"
    )
    assert 'tar -xzf "$mercury" -C "$res/tools" --exclude=\'mercury/dev\'' in script and "mercury/$needed" in script
    assert script.index("launcher.c") < script.index("prune.py --macos"), "the launcher is linked before the headers go"
    assert (
        script.index("compileall")
        < script.index("codesign --force --sign -")
        < script.index("codesign --verify --deep --strict")
        < script.index("hdiutil create")
    ), "bytecode first, then every file is signed and sealed, then the image"
    assert 'sign_list.py" "$app" | tr' in script and "-P 8" not in script, (
        "the files that are nobody's program, one after the other"
    )
    needs = re.findall(r'^need "([^"]+)" "', script, re.M)
    assert len(needs) >= 11 and script.index("need()") < script.index("codesign --force --sign -"), (
        "every piece is checked, with its own words, before the signing starts"
    )
    assert (
        all(path.startswith(("$contents/", "$res/")) for path in needs)
        and any("libpython3.13.dylib" in path for path in needs)
        and any("webview/platforms/cocoa.py" in path for path in needs)
        and any("WebKit/__init__.py" in path for path in needs)
    )
    assert "codesign --force --deep" not in script and "--entitlements" not in script, (
        "each piece signed once by name, no helper app with entitlements of its own; the verification is deep"
    )
    assert "find -L" not in script and "-exec test -e {} \\;" in script, "BSD find refuses -delete under -L"
    smoke = SMOKE.read_text(encoding="utf-8")
    assert "\\|" not in smoke and "grep -E -qv" in smoke, "BSD grep has no \\| in a basic expression"
    assert (
        "Info.plist.in" in script
        and "@VERSION@" in script
        and "@BUILD@" in script
        and "make_icns.py" in script
        and "*.lproj" in script
    )
    assert 'ln -s /Applications "$stage/Applications"' in script and "-format ULMO" in script


def test_the_info_plist_names_the_launcher_the_icon_the_identifier_the_microphone_and_bluetooth_in_every_language() -> (
    None
):
    text = (
        (PACKAGING / "Info.plist.in")
        .read_text(encoding="utf-8")
        .replace("@VERSION@", "0.16.0-rc1")
        .replace("@BUILD@", "0.16.0")
        .replace("@MIN_OS@", "14.0")
    )
    plist = plistlib.loads(text.encode("utf-8"))
    assert (
        plist["CFBundleExecutable"] == "NeoAPRS"
        and plist["CFBundleIconFile"] == "NeoAPRS.icns"
        and plist["CFBundleIdentifier"] == "eu.oh2gba.neoaprs"
        and plist["CFBundlePackageType"] == "APPL"
    )
    assert (
        plist["CFBundleShortVersionString"] == "0.16.0-rc1"
        and plist["CFBundleVersion"] == "0.16.0"
        and plist["LSMinimumSystemVersion"] == "14.0"
        and plist["NSHighResolutionCapable"] is True
    )
    assert plist["NSMicrophoneUsageDescription"]
    from neoaprs.cli.servicelaunchd import LABEL

    assert plist["CFBundleIdentifier"] == LABEL, "the launchd agent and the bundle are the same thing to the system"
    folders = sorted(p.name for p in (PACKAGING / "lproj").iterdir())
    assert folders == sorted(f"{code}.lproj" for code in LANGUAGES) and LANGUAGES and len(LANGUAGES) == 9
    english = english_bluetooth = ""
    for folder in folders:
        strings = (PACKAGING / "lproj" / folder / "InfoPlist.strings").read_text(encoding="utf-8")
        found = re.search(r'^"NSMicrophoneUsageDescription" = "(.+)";$', strings, re.M)
        bluetooth = re.search(r'^"NSBluetoothAlwaysUsageDescription" = "(.+)";$', strings, re.M)
        assert found and found.group(1).strip() and "NeoAPRS" in found.group(1), folder
        assert bluetooth and "NeoAPRS" in bluetooth.group(1) and "Bluetooth" in bluetooth.group(1), (
            f"{folder}: Bluetooth LE ships in the download, and macOS asks the user first"
        )
        if folder == "en.lproj":
            english, english_bluetooth = found.group(1), bluetooth.group(1)
    assert (
        english == plist["NSMicrophoneUsageDescription"]
        and english_bluetooth == plist["NSBluetoothAlwaysUsageDescription"]
    ), "the plist's own sentences are the English ones"


def test_the_smoke_test_opens_the_image_checks_the_signature_and_runs_the_bundled_mercury_unless_told_that_there_is_none() -> (
    None
):
    smoke = SMOKE.read_text(encoding="utf-8")
    assert (
        "--no-mercury) with_mercury=0" in smoke
        and "tools/mercury" in smoke
        and "codesign --verify --deep --strict" in smoke
        and "hdiutil attach" in smoke
    )
    assert 'export HOME="$work/home"' in smoke, "the data folder of a Mac is under the home: the test's own"
    assert (
        "eu.oh2gba.neoaprs.plist" in smoke and "ProgramArguments.0" in smoke and "the web shell runs (window" in smoke
    )
    assert '[ "$program" -ef "$inner" ]' in smoke, (
        "the agent's program is compared as a file: a Mac spells its temporary folder /var/... and its real path /private/var/..."
    )
    assert '("macos-app", "arm64")' in smoke


def test_build_mercury_names_a_macs_tarball_by_apples_words_and_links_the_system_alone() -> None:
    module = load(ROOT / "scripts" / "build-mercury", "build_mercury")
    assert module.tarball_name(
        "arm64", "darwin"
    ) == f"mercury-{module.VERSION}-macos-arm64.tar.gz" and module.tarball_name("aarch64", "darwin").endswith(
        "-macos-arm64.tar.gz"
    )
    assert (
        module.tarball_name("aarch64", "linux") == f"mercury-{module.VERSION}-linux-aarch64.tar.gz"
        and module.machine_name("arm64", "linux") == "aarch64"
    )
    assert module.MACOS_MIN == "14.0" and module.MACOS_NEEDED_OK == (
        "/System/Library/Frameworks/",
        "/usr/lib/libSystem.",
    )
    source = (ROOT / "scripts" / "build-mercury").read_text(encoding="utf-8")
    assert 'env["MACOSX_DEPLOYMENT_TARGET"] = MACOS_MIN' in source and "otool" in source and "macOS 26" in source, (
        "why Rhizomatica's own universal build is not taken"
    )


# ---- universal files cut to arm64 (packaging/macos/thin.py), second interpreter, disk image

FAT = b"\xca\xfe\xba\xbe"


class FakeLipo:
    """lipo as thin.py asks it: `-archs FILE` says what the file holds (from the made-up table),
    `FILE -thin arm64 -output OUT` writes the arm64 part, a file it does not take is refused."""

    def __init__(self, table: dict[str, list[str]]) -> None:
        self.table = table
        self.calls: list[list[str]] = []

    def __call__(self, argv: list[str]) -> subprocess.CompletedProcess[str]:
        self.calls.append(argv)
        if argv[1] == "-archs":
            found = self.table.get(Path(argv[2]).name)
            return subprocess.CompletedProcess(
                argv, 0 if found else 1, " ".join(found or []) + "\n", "" if found else "lipo: not a Mach-O file\n"
            )
        source, out = Path(argv[1]), Path(argv[5])
        assert argv[2:5] == ["-thin", "arm64", "-output"]
        out.write_bytes(b"\xcf\xfa\xed\xfe" + source.read_bytes()[4:][: len(source.read_bytes()) // 2])
        self.table[source.name] = ["arm64"]
        return subprocess.CompletedProcess(argv, 0, "", "")


def fat_app(tmp_path: Path) -> Path:
    app = tmp_path / "NeoAPRS.app"
    site = app / "Contents" / "Resources" / "lib" / "python3.13" / "site-packages"
    files = {
        site / "PIL" / "_imaging.so": FAT + b"\0" * 2000,
        site / "PIL" / ".dylibs" / "Foo.framework" / "Versions" / "A" / "Foo": FAT + b"\0" * 400,
        site / "objc" / "_objc.so": FAT + b"\0" * 100,
        app / "Contents" / "MacOS" / "NeoAPRS": b"\xcf\xfa\xed\xfe" + b"\0" * 50,
        app / "Contents" / "Resources" / "bin" / "python3.13": b"\xcf\xfa\xed\xfe" + b"\0" * 50,
        app / "Contents" / "Resources" / "lib" / "python3.13" / "site-packages" / "x" / "Hello.class": FAT + b"\0" * 10,
    }
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (site / "objc" / "_objc.so").chmod(0o755)
    (site / "PIL" / ".dylibs" / "Foo.framework" / "Foo").symlink_to(Path("Versions") / "A" / "Foo")
    return app


def test_every_universal_file_is_cut_to_arm64_in_its_place_and_nothing_else_is_touched(tmp_path: Path) -> None:
    thin = load(PACKAGING / "thin.py", "thin")
    app = fat_app(tmp_path)
    lipo = FakeLipo({"_imaging.so": ["x86_64", "arm64"], "Foo": ["x86_64", "arm64"], "_objc.so": ["arm64", "x86_64"]})
    assert sorted(p.name for p in thin.fat_files(app)) == [
        "Foo",
        "Hello.class",
        "_imaging.so",
        "_objc.so",
    ], "by the universal header; not a link, not a thin file"
    assert sorted(line.split(":")[0].rsplit("/", 1)[-1] for line in thin.still_fat(app, lipo)) == [
        "Foo",
        "_imaging.so",
        "_objc.so",
    ]
    count, saved = thin.thin_all(app, lipo)
    assert count == 3 and saved > 0
    site = app / "Contents" / "Resources" / "lib" / "python3.13" / "site-packages"
    assert (site / "PIL" / "_imaging.so").read_bytes()[:4] == b"\xcf\xfa\xed\xfe"
    assert (site / "PIL" / ".dylibs" / "Foo.framework" / "Foo").is_symlink(), (
        "the link stays a link to the thinned file"
    )
    assert (site / "objc" / "_objc.so").stat().st_mode & 0o777 == 0o755, "the mode is kept"
    assert (app / "Contents" / "Resources" / "lib" / "python3.13" / "site-packages" / "x" / "Hello.class").read_bytes()[
        :4
    ] == FAT, "a file lipo does not take is left as it is"
    assert not list(app.rglob("*.thin")) and thin.still_fat(app, lipo) == []
    assert thin.main(["--check", str(app)], lipo) == 0


def test_a_universal_file_without_arm64_fails_the_build_and_one_left_fat_fails_the_check(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    thin = load(PACKAGING / "thin.py", "thin")
    app = fat_app(tmp_path)
    lipo = FakeLipo({"_imaging.so": ["x86_64", "arm64"], "Foo": ["x86_64"], "_objc.so": ["arm64"]})
    assert thin.main([str(app)], lipo) == 1 and "holds x86_64 and no arm64" in capsys.readouterr().err
    lipo = FakeLipo({"_imaging.so": ["x86_64", "arm64"], "Foo": ["arm64"], "_objc.so": ["arm64"]})
    app = fat_app(tmp_path / "untouched")
    assert thin.main(["--check", str(app)], lipo) == 1 and "_imaging.so: x86_64 arm64" in capsys.readouterr().err
    assert thin.main([str(app)], lipo) == 0 and "1 file(s) cut to arm64" in capsys.readouterr().out


def test_the_build_thins_after_the_pruning_and_before_the_bytecode_and_the_signing_and_checks_it() -> None:
    script = BUILD.read_text(encoding="utf-8")
    assert (
        script.index('prune.py" --macos "$res"')
        < script.index('thin.py" "$app"')
        < script.index('thin.py" --check "$app"')
        < script.index("compileall")
        < script.index("codesign --force --sign -")
    )
    assert "lipo otool" in script, "the tools are asked for before anything is built"


def test_the_interpreter_is_made_a_program_on_libpython_only_when_it_has_python_linked_in() -> None:
    script = BUILD.read_text(encoding="utf-8")
    assert (
        'links="$(otool -L "$python")"' in script
        and "if ! grep -q 'libpython3\\.13\\.dylib' <<<\"$links\"; then" in script
    ), "otool's output is read whole (a grep -q in a pipe would fail it under pipefail)"
    assert (
        script.index('packaging/macos/launcher.c"')
        < script.index('packaging/macos/python.c"')
        < script.index('prune.py" --macos "$res"')
    ), "built while the headers are there"
    assert "-lpython3.13 -Wl,-rpath,@executable_path/../lib" in script
    source = (PACKAGING / "python.c").read_text(encoding="utf-8")
    assert "#include <Python.h>" in source and "return Py_BytesMain(argc, argv);" in source


def test_the_disk_image_is_lzma_and_what_is_shipped_is_measured() -> None:
    script = BUILD.read_text(encoding="utf-8")
    assert "-format ULMO" in script and "UDZO" not in script and "zlib-level" not in script, (
        "lzma: macOS 10.15 and newer, and the app needs 14"
    )
    assert (
        script.index('shipped-size" --depth 6 --title')
        < script.index("hdiutil create")
        < script.index('shipped-size" "$target"')
    )


def test_the_macos_pruning_takes_the_type_stubs_and_keeps_dbm(tmp_path: Path) -> None:
    res = mac_tree(tmp_path)
    lib = res / "lib" / "python3.13"
    (lib / "lib-dynload" / "_dbm.cpython-313-darwin.so").write_bytes(b"x")
    done = subprocess.run(
        [sys.executable, "-I", str(ROOT / "packaging" / "appimage" / "prune.py"), "--macos", str(res)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    assert not list(lib.rglob("*.pyi")), "the stubs of the kept modules go too"
    assert (lib / "lib-dynload" / "_dbm.cpython-313-darwin.so").is_file(), (
        "on macOS _dbm is the system's NDBM, small: it stays"
    )
