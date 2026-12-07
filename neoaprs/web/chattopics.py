"""The topics of the chats on the Internet: Sked, its lines and its test board, and Neo."""

from typing import Any

from neoaprs.chat import Line
from neoaprs.controller import Controller

from .chatwire import ChatLineRow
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

    hub.add(Topic("chat", lambda: {"state": ctl.chat.state}))
    hub.add(Topic("chat_lines", lambda: {str(line.id): row(line) for line in ctl.chat.lines()}, item))
    hub.add(Topic("skeds", lambda: skeds_state(ctl.skeds)))
    hub.add(Topic("neo", lambda: NeoState.of(ctl.neo.state, ctl.neo.can_say, ctl.neo.lines(), ctl.neo.pending())))
