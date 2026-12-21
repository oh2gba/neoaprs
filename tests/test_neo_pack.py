"""scripts/neo-pack reads only what git tracks: a note or a scratch module left in the checkout stays out
of the pack that goes to Claude, and each language of the page gets its guidance and the page's own words."""

import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent


def test_the_pack_holds_the_tracked_manual_only(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    (checkout / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts" / "neo-pack", checkout / "scripts" / "neo-pack")
    files = {
        "docs/manual/README.md": "The manual. [Radios](radios.md)",
        "docs/manual/radios.md": "RADIOS PAGE",
        "docs/manual/notes.md": "MY OWN NOTES",
        "docs/RADIOS.md": "RADIO LIST",
        "neoaprs/kept.py": '"""KEPT MODULE."""\n',
        "neoaprs/scratch.py": '"""SCRATCH MODULE."""\n',
    }
    for name, text in files.items():
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(checkout)], check=True)
    tracked = ["docs/manual/README.md", "docs/manual/radios.md", "docs/RADIOS.md", "neoaprs/kept.py"]
    subprocess.run(["git", "-C", str(checkout), "add", "--", *tracked], check=True)
    out = tmp_path / "pack.txt"
    done = subprocess.run(
        [sys.executable, str(checkout / "scripts" / "neo-pack"), str(out)], capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    pack = out.read_text(encoding="utf-8")
    assert all(word in pack for word in ("RADIOS PAGE", "RADIO LIST"))
    assert all(word not in pack for word in ("MY OWN NOTES", "SCRATCH MODULE", "KEPT MODULE")), "no code in the pack"


LANGS = ("en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR")
FLAT = ("de", "fr")  # a catalogue of one file, ui/src/i18n/<code>.ts; the others have a folder of files


def checkout_with_languages(tmp_path: Path, labels: dict[str, str] | None = None) -> Path:
    """A checkout with a small manual, the nine languages of the page, their guidance and the tray's words,
    all tracked, and an untracked catalogue file of Finnish."""
    checkout = tmp_path / "checkout"
    (checkout / "scripts").mkdir(parents=True)
    shutil.copy(ROOT / "scripts" / "neo-pack", checkout / "scripts" / "neo-pack")
    english = {
        "tab.settings": "Settings",
        "settings.beacon.tip1": "A tip that is no label",
        "settings.long": "A sentence that the page shows under a box.",
        "settings.fill": "Every {minutes} min",
        "settings.same": "APRS-IS",
        "error.radio.gone": "Gone",
        **(labels or {}),
    }
    files = {
        "docs/manual/README.md": "The manual.",
        "docs/RADIOS.md": "RADIO LIST",
        "ui/src/i18n/locales.ts": "".join(f'  {{ code: "{code}", name: "{code}", messages: x }},\n' for code in LANGS),
        "ui/src/i18n/en/settings.ts": "".join(f'  "{k}": {json.dumps(v)},\n' for k, v in english.items()),
        "ui/src/i18n/en.ts": "export const en = { ...settings };\n",
        "neoaprs/desktop/traywords.py": (
            'ENGLISH = {"browser": "Open in browser", "quit": "Quit"}\n'
            'WORDS = {"en": ENGLISH, "fi": {"browser": "Avaa selaimessa", "quit": "Lopeta"}}\n'
        ),
    }
    for code in LANGS:
        files[f"server/neo/lang/{code}.txt"] = f"GUIDANCE OF {code}\n"
        if code == "en":
            continue
        said = "".join(
            f'  "{k}": {json.dumps(v if k == "settings.same" else f"{v} ({code})")},\n' for k, v in english.items()
        )
        files[f"ui/src/i18n/{code}.ts" if code in FLAT else f"ui/src/i18n/{code}/settings.ts"] = said
    for name, text in files.items():
        (checkout / name).parent.mkdir(parents=True, exist_ok=True)
        (checkout / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(checkout)], check=True)
    subprocess.run(["git", "-C", str(checkout), "add", "--", *files], check=True)
    (checkout / "ui/src/i18n/fi/draft.ts").write_text('  "tab.draft": "Draft",\n', encoding="utf-8")
    english_draft = checkout / "ui/src/i18n/en/draft.ts"
    english_draft.write_text('  "tab.draft": "Draft",\n', encoding="utf-8")
    return checkout


def run_pack(checkout: Path, out: Path, *more: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(checkout / "scripts" / "neo-pack"), *more, str(out)],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_each_language_of_the_page_gets_its_guidance_and_the_pages_own_words_from_tracked_files(
    tmp_path: Path,
) -> None:
    checkout = checkout_with_languages(tmp_path)
    out = tmp_path / "out" / "pack.txt"
    out.parent.mkdir()
    done = run_pack(checkout, out)
    assert done.returncode == 0, done.stderr
    made = {path.stem: path.read_text(encoding="utf-8") for path in (out.parent / "lang").glob("*.txt")}
    assert sorted(made) == sorted(LANGS)
    assert made["en"] == "GUIDANCE OF en\n", "English gets its guidance only"
    fi = made["fi"]
    assert fi.startswith("GUIDANCE OF fi\n")
    assert "Settings = Settings (fi)\n" in fi and "Open in browser = Avaa selaimessa\n" in fi
    assert "Settings = Settings (de)\n" in made["de"] and "Settings = Settings (pt-BR)\n" in made["pt-BR"]
    for left_out in ("A tip", "A sentence", "{minutes}", "APRS-IS", "Gone", "Draft"):
        assert left_out not in fi, left_out
    listed = subprocess.run(
        [sys.executable, str(checkout / "scripts" / "neo-pack"), "--languages"], capture_output=True, text=True
    )
    assert listed.stdout.split() == list(LANGS)


def test_a_language_without_its_guidance_or_over_the_cap_is_refused_and_nothing_is_written(tmp_path: Path) -> None:
    checkout = checkout_with_languages(tmp_path, {f"settings.row{n}": f"Row number {n:05d}" for n in range(1500)})
    out = tmp_path / "pack.txt"
    done = run_pack(checkout, out)
    assert done.returncode == 1 and "over 28000" in done.stderr
    assert not out.exists() and not (tmp_path / "lang").exists()

    small = checkout_with_languages(tmp_path / "small")
    subprocess.run(["git", "-C", str(small), "rm", "-q", "--cached", "--", "server/neo/lang/ja.txt"], check=True)
    done = run_pack(small, out)
    assert done.returncode == 1 and "no guidance for the language ja" in done.stderr and not out.exists()


def load_pack() -> Any:
    loader = importlib.machinery.SourceFileLoader("neo_pack", str(ROOT / "scripts" / "neo-pack"))
    spec = importlib.util.spec_from_loader("neo_pack", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def test_the_language_files_of_this_checkout_stay_under_the_cap_and_name_what_the_users_were_told_in_english() -> None:
    pack = load_pack()
    tray = pack.tray_words()
    english = {**tray["en"], **pack.catalogue("en")}
    assert pack.languages() == list(LANGS)
    for code in LANGS[1:]:
        guidance = (ROOT / "server" / "neo" / "lang" / f"{code}.txt").read_text(encoding="utf-8")
        assert len(guidance.splitlines()) <= 60, code
        table = pack.label_table(english, {**tray[code], **pack.catalogue(code)})
        size = len((guidance + pack.TABLE_HEAD + table).encode("utf-8"))
        assert 10_000 < size < pack.MAX_LANG_BYTES, (code, size)
        assert "\nOpen in browser = " in "\n" + table and "\nSettings = " in "\n" + table, code
