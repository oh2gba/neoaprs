"""The topics of the chats on the Internet: Sked, its lines and its test board, and Neo."""

from typing import Any

from neoaprs.chat import Line
from neoaprs.controller import Controller

from .chatwire import ChatLineRow
from .wirebase import with_registration
from .hub import StateHub, Topic
from .neowire import NeoState
from .skedview import skeds_state


def chat_topics(hub: StateHub, ctl: Controller) -> None:
    """Add the topics of Sked, its chat and its test board, and of Neo."""

    def row(line: Line) -> dict[str, Any]:
        return ChatLineRow.of(line, ctl.chat.ours(line))

    def item(key: str) -> dict[str, Any] | None:
        line = ctl.chat.line(int(key)) if key.isdigit() else None
        return None if line is None else row(line)

    def neo() -> dict[str, Any]:
        neo = ctl.neo
        return NeoState.of(neo.state, neo.can_say, neo.lines(), neo.pending(), ctl.registration.state)

    def chat() -> dict[str, Any]:
        why = ctl.chat.why
        return {"state": ctl.chat.state} | ({"why": why} if why else {}) | with_registration(ctl.registration.state)

    hub.add(Topic("chat", chat))
    hub.add(Topic("chat_lines", lambda: {str(line.id): row(line) for line in ctl.chat.lines()}, item))
    hub.add(Topic("skeds", lambda: skeds_state(ctl.skeds, ctl.registration.state)))
    hub.add(Topic("neo", neo))
