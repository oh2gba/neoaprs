"""The browser suite's way of choosing a tab (tests/browser/drive.py `show_tab`), on a page made up here: a tab
under More is found by its name among the tabs the station offers, so a tab that is not offered moves no other."""

from dataclasses import dataclass, field
from typing import Any

from tests.browser import drive


@dataclass
class Item:
    page: "Page"
    name: str

    def count(self) -> int:
        return 1 if self.name in self.page.shown() else 0

    def click(self) -> None:
        assert self.count() == 1, f"no {self.name} to click"
        self.page.clicked.append(self.name)
        if self.name == "more":
            self.page.menu_open = True
        elif self.name in self.page.offered:
            self.page.tab = self.name


@dataclass
class Page:
    """Some tabs in the bar, the rest of the offered ones under More, in their order."""

    offered: list[str]
    bar: int
    menu_open: bool = False
    tab: str = ""
    clicked: list[str] = field(default_factory=list)

    def shown(self) -> list[str]:
        menu = self.offered[self.bar :] if self.menu_open else []
        return [*self.offered[: self.bar], *menu, "more"]

    def locator(self, selector: str) -> Item:
        if selector == "#tabmenu-button":
            return Item(self, "more")
        if selector.startswith("#tab-"):
            return (
                Item(self, selector.removeprefix("#tab-"))
                if selector[5:] in self.offered[: self.bar]
                else Item(self, "")
            )
        prefix = '.tabmenu-item[data-tab="'
        assert selector.startswith(prefix), f"a More entry is chosen by its tab's name, not {selector}"
        return Item(self, selector.removeprefix(prefix).removesuffix('"]'))

    def wait_for_function(self, script: str, arg: Any = None) -> None:
        assert self.tab == arg, f"{arg} is not shown"

    def evaluate(self, script: str, arg: Any = None) -> None:
        return None


def test_a_tab_under_more_is_chosen_by_its_name_also_when_a_tab_before_it_is_not_offered() -> None:
    offered = [tab for tab in drive.TABS if tab != "digipeater"]
    for tab in offered:
        page = Page(offered, bar=4)
        drive.show_tab(page, tab)
        assert page.tab == tab
        assert page.clicked == ([tab] if tab in offered[:4] else ["more", tab])
