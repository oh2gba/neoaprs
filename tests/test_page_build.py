"""The built page: neoaprs/page/ is what ui/ builds and nothing else, with no NeoAPRS version in it.
The first tests look at page/ alone; the last two build ui/ into a temporary folder, without and
with encrypted messages, and are skipped without node.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from neoaprs.web import server as web_server
from tests.support.env import Env

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "ui"
PAGE = ROOT / "neoaprs" / "page"
VITE = UI / "node_modules" / ".bin" / "vite"
HINT = "run scripts/build-page and commit neoaprs/page/"

SHIPPED = (
    "symbols/primary.png",
    "symbols/alternate.png",
    "symbols/overlay.png",
    "symbols/SOURCE.txt",
    "symbols/COPYRIGHT.txt",
    "fonts/NotoSans-Regular/0-255.pbf",
    "fonts/NotoSans-Medium/0-255.pbf",
    "fonts/OFL.txt",
    # The desktop app's window asks for it at every start: without it the log said 404 each time
    "favicon.ico",
    "manifest.webmanifest",
    "sw.js",
    "icons/icon.svg",
    "icons/icon-192.png",
    "icons/icon-512.png",
    "icons/icon-maskable-512.png",
    "icons/apple-touch-icon.png",
)


def tree(folder: Path) -> dict[str, str]:
    """Every file under `folder` (relative path) with the hash of its content."""
    return {
        p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(folder.rglob("*"))
        if p.is_file()
    }


NODE_NEEDED = (22, 22, 2)  # what the page's build tools need (as scripts/check)


def node_version(node: str) -> tuple[int, ...]:
    try:
        out = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return ()
    return tuple(int(n) for n in re.findall(r"\d+", out)[:3])


def node_dir() -> str | None:
    """The folder of a node new enough: the one on the PATH, else the newest of the operator's
    ~/.nvm (the tests run with an empty HOME, so the real one is looked up)."""
    found = shutil.which("node")
    if found and node_version(found) >= NODE_NEEDED:
        return str(Path(found).parent)
    if sys.platform == "win32":
        return None  # (no nvm there, and no pwd)
    import pwd

    versions = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".nvm" / "versions" / "node"
    newest = (
        sorted(versions.glob("v*/bin/node"), key=lambda p: [int(n) for n in re.findall(r"\d+", p.parent.parent.name)])
        if versions.is_dir()
        else []
    )
    return str(newest[-1].parent) if newest and node_version(str(newest[-1])) >= NODE_NEEDED else None


def test_the_built_page_is_there_and_works_from_any_path() -> None:
    html = (PAGE / "index.html").read_text(encoding="utf-8")
    assert '<div id="app">' in html and '<script type="module"' in html
    files = tree(PAGE)
    refs = [r for r in re.findall(r'(?:src|href)="([^"]+)"', html) if not r.startswith("data:")]
    assert refs, "index.html names no script and no style sheet"
    for ref in refs:
        assert ref.startswith("./"), (
            f"{ref}: a path from the root of the site would break the page behind a prefix; the build must use base './'"
        )
        assert ref[2:] in files, f"{ref} is named in index.html but is not in page/: {HINT}"
    assert all(re.search(r"-[\w-]{8}\.(m?js|css|woff2|txt)$", name) for name in files if name.startswith("assets/")), (
        "the files in assets/ carry the hash of their content"
    )


def test_the_page_preloads_its_fonts_and_the_worker_keeps_them_from_its_install() -> None:
    """The font files the style sheet names are preloaded by the shell, where the service worker finds
    the files it keeps after the shell has come; their licence is beside them."""
    html = (PAGE / "index.html").read_text(encoding="utf-8")
    css = "".join(p.read_text(encoding="utf-8") for p in (PAGE / "assets").glob("index-*.css"))
    fonts = sorted(set(re.findall(r"url\(\./(atkinson-hyperlegible-(?:next|mono)-[\w-]{8}\.woff2)\)", css)))
    assert len(fonts) == 2, f"the style sheet names {fonts}: {HINT}"
    preloads = re.findall(
        r'<link\s+rel="preload"\s+href="\./assets/([^"]+)"\s+as="font"\s+type="font/woff2"\s+crossorigin\s*/?>', html
    )
    assert sorted(preloads) == fonts, "each font is preloaded, with crossorigin (fonts are fetched in CORS mode)"
    worker = (PAGE / "sw.js").read_text(encoding="utf-8")
    shell = re.search(r"html\.match\(/(.+?)/g\)", worker)
    hashed = re.search(r"const HASHED = /(.+?)/;", worker)
    assert shell and hashed, "sw.js no longer reads the shell's assets as this test does"
    kept = {name[2:] for name in re.findall(shell.group(1), html) if re.fullmatch(hashed.group(1), name[2:])}
    assert {f"assets/{name}" for name in fonts} <= kept
    assert any(re.fullmatch(r"assets/atkinson-hyperlegible-OFL-[\w-]{8}\.txt", n) for n in tree(PAGE)), (
        "the fonts' licence travels with them"
    )


def test_the_page_lives_under_the_content_security_policy_of_the_daemon() -> None:
    """neoaprs/web/headers.py allows the page's own scripts, styles and workers and nothing else: no
    inline script or handler, no blob or eval, and the map's worker is a file the page ships."""
    html = (PAGE / "index.html").read_text(encoding="utf-8")
    assert not re.search(r"<script(?![^>]*\bsrc=)", html), "an inline script is not allowed by script-src 'self'"
    assert not re.search(r"\son\w+=", html), "an inline event handler is not allowed"
    assert not re.search(r"https?://", html.replace("http://www.w3.org/2000/svg", "")), (
        "the shell names an address that is not the page's own"
    )
    files = tree(PAGE)
    assert any(re.fullmatch(r"assets/maplibre-gl-worker-[\w-]{8}\.mjs", n) for n in files), (
        "the map's worker file is not in page/assets: MapLibre would make one from a blob, which the policy forbids"
    )
    assert not any(n.endswith(".map") or any(part.startswith(".") for part in n.split("/")) for n in files), (
        "the daemon serves no source map and nothing whose name begins with a dot"
    )


def test_the_files_the_page_reads_at_run_time_are_shipped() -> None:
    files = tree(PAGE)
    for name in SHIPPED:
        assert name in files, f"{name} is read by the page at run time (ui/public/): {HINT}"
    for gone in ("js", "vendor", "style.css", "package.json"):
        assert not (PAGE / gone).exists(), f"page/{gone} is of the page before the build: {HINT}"


def test_the_worker_is_named_by_the_files_of_the_page_it_belongs_to() -> None:
    """vite.config.ts puts a hash of every file but sw.js into sw.js (the names of its caches), so a
    changed file is a changed worker and nothing else is: this makes the same hash from the
    committed files, which finds a page/ that was edited by hand or built from another ui/ without
    node."""
    hash_ = hashlib.sha256()
    for path in sorted(
        (p for p in PAGE.rglob("*") if p.is_file() and p.relative_to(PAGE).as_posix() != "sw.js"),
        key=lambda p: p.relative_to(PAGE).as_posix().encode(),
    ):
        hash_.update(path.relative_to(PAGE).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    worker = (PAGE / "sw.js").read_text(encoding="utf-8")
    assert f'const BUILD = "{hash_.hexdigest()[:10]}";' in worker, f"sw.js does not name the files of page/: {HINT}"


def test_nothing_of_the_page_reads_the_version_of_neoaprs() -> None:
    """The version is written in neoaprs/__init__.py and the daemon tells it to the page in hello;
    the page's build and its worker never read it, which is why a version bump does not rebuild the
    page."""
    build = [UI / "vite.config.ts", UI / "env.d.ts", *(p for p in (UI / "sw").rglob("*") if p.is_file())]
    for source in build:
        assert "__init__.py" not in source.read_text(encoding="utf-8"), (
            f"{source.relative_to(ROOT)} reads the version of NeoAPRS: the page learns it from hello"
        )
    for source in (p for p in (UI / "src").rglob("*") if p.suffix in (".ts", ".vue") and ".test." not in p.name):
        assert "PAGE_VERSION" not in source.read_text(encoding="utf-8"), (
            f"{source.relative_to(ROOT)} has the version of NeoAPRS built in: the page learns it from hello"
        )


# What only the page's code for encrypted messages has (the Key menu, the padlock, the key in the
# Settings tab, its commands).
ENCRYPTION_MARKS = (
    "message_key_new",
    "forget_station_key",
    "routemenu keymenu",
    "set-message-key",
    "M3.8 5.4V3.9",
    "M5 7V5a3",
)


def page_scripts(folder: Path) -> str:
    return "".join(p.read_text(encoding="utf-8") for p in sorted((folder / "assets").glob("*.js")))


def test_the_committed_page_has_no_code_of_encrypted_messages() -> None:
    """Encrypted messages are a switch of the build (NEOAPRS_ENCRYPTION=1, ui/vite.config.ts) and
    every release is built without it, the page as well as the wheel."""
    scripts = page_scripts(PAGE)
    assert [mark for mark in ENCRYPTION_MARKS if mark in scripts] == [], f"page/ was built with the switch: {HINT}"


# The words of encrypted messages: the catalogues are one for both builds, so a page built without
# the switch still holds them.
ENCRYPTION_WORDS = ("Send my key", "Forget key", "Encrypted messages")


def test_the_marks_are_code_and_the_words_of_encrypted_messages_stay_in_the_committed_page() -> None:
    catalogues = "".join(p.read_text(encoding="utf-8") for p in sorted((UI / "src" / "i18n").rglob("*.ts")))
    assert [mark for mark in ENCRYPTION_MARKS if mark in catalogues] == []
    assert [word for word in ENCRYPTION_WORDS if word not in catalogues] == []
    scripts = page_scripts(PAGE)
    assert [word for word in ENCRYPTION_WORDS if word not in scripts] == []


def needs_vite[F: Callable[..., object]](test: F) -> F:
    no_node = pytest.mark.skipif(
        node_dir() is None, reason="no node 22.22.2 or newer (on the PATH or in ~/.nvm): the page is not rebuilt"
    )
    no_modules = pytest.mark.skipif(
        not VITE.exists(), reason="ui/node_modules is not installed (cd ui && npm ci): the page is not rebuilt"
    )
    return no_node(no_modules(test))


def build(out: Path, encryption: bool = False) -> None:
    env = {k: v for k, v in os.environ.items() if k != "NEOAPRS_ENCRYPTION"}
    env |= {"PATH": f"{node_dir()}{os.pathsep}{os.environ['PATH']}", "NEOAPRS_OUT": str(out)}
    if encryption:
        env["NEOAPRS_ENCRYPTION"] = "1"
    r = subprocess.run(
        # (each test builds into a folder of its own, so vite's one-build-at-a-time lock is not needed)
        [str(VITE), "build", "--bypass-lock", "--logLevel", "error"],
        cwd=UI,
        env=env,
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@needs_vite
@pytest.mark.slow("builds the whole page with vite")
def test_the_page_is_what_the_source_builds(tmp_path: Path) -> None:
    fresh_dir = tmp_path / "fresh"
    build(fresh_dir)
    fresh, kept = tree(fresh_dir), tree(PAGE)
    assert sorted(fresh) == sorted(kept), (
        f"page/ and a fresh build have different files: only built {sorted(set(fresh) - set(kept))}, only in page/ {sorted(set(kept) - set(fresh))}; {HINT}"
    )
    stale = [name for name in fresh if fresh[name] != kept[name]]
    assert not stale, f"page/ is out of date ({', '.join(stale)}): {HINT}"


@needs_vite
@pytest.mark.slow("builds the whole page with vite")
async def test_a_page_built_with_the_switch_has_the_keys_and_the_padlock_and_the_daemon_serves_them(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    page = tmp_path / "page"
    build(page, encryption=True)
    assert [mark for mark in ENCRYPTION_MARKS if mark not in page_scripts(page)] == []
    monkeypatch.setattr(web_server, "PAGE_DIR", page)
    e = Env(tmp_path / "data", web=True)
    await e.start()
    served = ""
    for name in re.findall(r'src="\./(assets/[^"]+\.js)"', (await e.fetch("/")).body.decode()):
        served += (await e.fetch(f"/{name}")).body.decode()
    await e.stop()
    assert served and [mark for mark in ENCRYPTION_MARKS if mark not in served] == []
