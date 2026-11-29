"""The page's own font files (scripts/make-fonts, ui/src/assets/fonts/): every character the page writes is in
both fonts or named as left to the system's font, and the licence is beside them. That the committed files are
what the script builds from the pinned upstream fonts is `scripts/make-fonts --check`, in the stage page.
"""

import importlib.machinery
import importlib.util
import re
from pathlib import Path
from types import ModuleType

import pytest

from tests.conftest import ROOT

SCRIPT = ROOT / "scripts" / "make-fonts"


@pytest.fixture(scope="module")
def fonts() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("make_fonts", str(SCRIPT))
    spec = importlib.util.spec_from_loader("make_fonts", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def write(tree: Path, name: str, text: str) -> None:
    (tree / name).parent.mkdir(parents=True, exist_ok=True)
    (tree / name).write_text(text, encoding="utf-8")


def test_every_character_of_the_page_is_in_both_fonts_or_left_to_the_system(fonts: ModuleType) -> None:
    assert fonts.uncovered(fonts.page_characters(), fonts.committed_cmaps()) == {}


def test_a_character_neither_font_has_is_named_with_its_file(fonts: ModuleType, tmp_path: Path) -> None:
    write(tmp_path, "components/Row.vue", "<template><span>Ŗ → ok</span></template>")
    used = fonts.page_characters(tmp_path)
    assert fonts.uncovered(used, fonts.committed_cmaps()) == {"Ŗ": ["components/Row.vue"]}


def test_japanese_test_files_and_the_pseudo_locale_are_not_the_fonts_to_cover(
    fonts: ModuleType, tmp_path: Path
) -> None:
    write(tmp_path, "i18n/ja/map.ts", 'export default { "map.title": "地図をダウンロード、。" };')
    write(tmp_path, "i18n/pseudo.ts", "const marks = 'ƀ ɱ';")
    write(tmp_path, "lib/x.test.ts", "expect('Ẋ')")
    assert fonts.page_characters(tmp_path) == {}


def test_the_list_left_to_the_system_names_only_what_the_page_uses_and_the_fonts_lack(fonts: ModuleType) -> None:
    used = fonts.page_characters()
    cmaps = fonts.committed_cmaps()
    assert [c for c in fonts.SYSTEM_GLYPHS if c not in used] == []
    assert [c for c in fonts.SYSTEM_GLYPHS if all(ord(c) in cmap for cmap in cmaps.values())] == []


def test_the_licence_travels_with_the_fonts(fonts: ModuleType) -> None:
    licence = (fonts.OUT / "OFL.txt").read_text(encoding="utf-8")
    assert "The Atkinson Hyperlegible Next Project Authors" in licence
    assert "The Atkinson Hyperlegible Mono Project Authors" in licence
    assert "SIL OPEN FONT LICENSE Version 1.1" in licence
    assert sorted(p.name for p in fonts.OUT.iterdir()) == sorted([*fonts.FONTS, "OFL.txt"])


SITE = ROOT / "site"


def test_the_site_has_the_same_files_and_names_them_as_the_page_does(fonts: ModuleType) -> None:
    for name in [*fonts.FONTS, "OFL.txt"]:
        assert (SITE / "fonts" / name).read_bytes() == (fonts.OUT / name).read_bytes(), f"site/fonts/{name}"
    style = (SITE / "style.css").read_text(encoding="utf-8")
    page = (ROOT / "ui" / "src" / "styles" / "fonts.css").read_text(encoding="utf-8")
    faces = re.findall(r"@font-face\s*{[^}]*}", page)
    assert len(faces) == 2 and all(face.replace("../assets/fonts/", "fonts/") in style for face in faces)
    assert re.search(r'--font: "Atkinson Hyperlegible Next", system-ui,', style)
    assert re.search(r'--mono: "Atkinson Hyperlegible Mono", ui-monospace,', style)


def test_every_page_of_the_site_may_load_the_font_and_asks_for_it_first() -> None:
    policy = re.compile(r"Content-Security-Policy\"? (?:content=)?\"([^\"]+)\"")
    htaccess = (ROOT / "server" / "neo" / ".htaccess").read_text(encoding="utf-8")
    assert "font-src 'self'" in policy.findall(htaccess)[0]
    assert "AddType font/woff2 .woff2" in htaccess
    versions = set()
    for page in sorted(SITE.glob("*.html")):
        html = page.read_text(encoding="utf-8")
        assert all("font-src 'self'" in p for p in policy.findall(html)), page.name
        assert (
            '<link rel="preload" href="fonts/atkinson-hyperlegible-next.woff2" as="font" type="font/woff2" crossorigin>'
            in html
        ), page.name
        versions |= set(re.findall(r'href="style\.css\?v=(\d+)"', html))
    assert len(versions) == 1, f"every page names the same style sheet: {versions}"
