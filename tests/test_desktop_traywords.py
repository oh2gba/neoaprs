"""The tray's words (neoaprs/desktop/traywords.py): every language has every word, and the language
is the system's, chosen as the page chooses."""

import re
from pathlib import Path

import pytest

from neoaprs.desktop import traywords
from neoaprs.desktop.menu import AppActions
from neoaprs.desktop.session import Session
from neoaprs.desktop.traywords import ENGLISH, WORDS, language, system_tags
from tests.support.fakeshell import FakeFrame

PAGE_LANGUAGES = {"en", "de", "es", "fi", "fr", "it", "ja", "nl", "pt-BR"}


def test_the_tray_speaks_the_nine_languages_of_the_page_each_with_every_word_and_its_placeholders() -> None:
    assert set(WORDS) == PAGE_LANGUAGES
    for code, words in WORDS.items():
        assert set(words) == set(ENGLISH), code
        for key, text in words.items():
            assert re.findall(r"\{\w+\}", text) == re.findall(r"\{\w+\}", ENGLISH[key]), (code, key)
            assert "NeoAPRS" in text or "NeoAPRS" not in ENGLISH[key], (code, key)
            assert not re.search(r"daemon|neoaprs[-.]|\.log\b|/|\\\\", text, re.I), (code, key)


@pytest.mark.parametrize(
    ("tags", "code"),
    [
        (["de_DE.UTF-8"], "de"),
        (["pt_BR.UTF-8"], "pt-BR"),
        (["pt_PT"], "pt-BR"),
        (["sv_SE", "fi_FI.UTF-8"], "fi"),
        (["C.UTF-8", "fr_CA"], "fr"),
        (["ja-JP"], "ja"),
        (["C", "POSIX"], "en"),
        ([], "en"),
        (["sv"], "en"),
    ],
)
def test_the_language_is_the_first_of_the_systems_that_the_page_has(tags: list[str], code: str) -> None:
    assert language(tags) == code


def test_on_linux_the_languages_come_from_the_locale_settings_language_first() -> None:
    environ = {"LANGUAGE": "nl:en", "LANG": "de_DE.UTF-8"}
    assert system_tags("linux", environ) == ["nl", "en", "de_DE.UTF-8"]
    assert language(system_tags("linux", {"LC_ALL": "it_IT.UTF-8"})) == "it"


@pytest.mark.expects_errors
def test_the_menu_and_the_notices_are_in_the_language_given() -> None:
    frame = FakeFrame(has_window=False)
    finnish = WORDS["fi"]

    def fails(data: Path) -> object:
        raise OSError("disk full")

    actions = AppActions(
        Session(Path("data"), "http://127.0.0.1:7303/", True), frame, None, support=fails, words=finnish
    )  # type: ignore[arg-type]
    assert [item.label for item in actions.items() if not item.separator] == [
        finnish["open"],
        finnish["support"],
        finnish["stop_quit"],
    ]
    actions.collect_support()
    assert frame.told == [finnish["support_failed"]]
    assert traywords.for_system() in WORDS.values()
