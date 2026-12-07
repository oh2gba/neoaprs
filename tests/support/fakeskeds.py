"""A stand-in for the sked server (server/neo/api/v1/skeds.php) on a free loopback port."""

import asyncio
import json
import re
from typing import Any

from tests.support.env import remember_stop
from tests.support.fakeregister import FakeRegistrar
from tests.support.loopbackserver import LoopbackServer


class FakeSkeds(LoopbackServer):
    def __init__(self) -> None:
        self.rows: list[dict[str, str]] | None = None  # None: no board yet
        self.past: list[dict[str, str]] | None = None  # None: a server without past tests (skeds-past.json)
        self.past_gets = 0
        self.closed = False
        self.raw: bytes | None = None
        self.refuse: tuple[str, int] | None = None
        self.owners: dict[str, str] = {}  # id -> the token that posted it
        self.posts: list[dict[str, Any]] = []
        self.registrar = FakeRegistrar()  # the refusal of an add; register.php is the chat's (FakeChat)
        self.gets: list[tuple[str, dict[str, str]]] = []
        self.counter = 0

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/skeds.json"

    def board(self) -> dict[str, Any]:
        return {"v": 1, "written": "2026-11-13T17:02:11Z", "closed": self.closed, "skeds": self.rows or []}

    def past_board(self) -> dict[str, Any]:
        return {"v": 1, "written": "2026-11-13T17:02:11Z", "past": self.past or []}

    def _done(self, body: dict[str, Any], head: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        extra = {"past": self.past_board()} if body.get("past") is True and self.past is not None else {}
        return 200, {**head, "board": self.board(), **extra}

    def _answer(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        self.posts.append(body)
        if self.refuse is not None:
            return self.refuse[1], {"ok": False, "reason": self.refuse[0]}
        rows = self.rows if self.rows is not None else []
        if body.get("action") == "add":
            # the server takes an add only with the installation id the update check sends
            if not re.fullmatch(r"[0-9a-f]{32}", str(body.get("installation", ""))):
                return 400, {"ok": False, "reason": "bad_request"}
            if (refused := self.registrar.write(body.get("installation"))) is not None:
                return refused
            self.counter += 1
            ident = f"{self.counter:012x}"
            rows.append(
                {
                    "id": ident,
                    "call": body["call"],
                    "from": body["from"],
                    "to": body["to"],
                    "dial": body["dial"],
                    "note": body.get("note", ""),
                }
            )
            self.owners[ident] = body["token"]
            self.rows = sorted(rows, key=lambda r: (r["from"], r["id"]))
            return self._done(body, {"ok": True, "id": ident})
        if body.get("action") == "remove":
            # A row nobody here posted is nobody's: the moderator's
            if any(r["id"] == body["id"] for r in rows) and self.owners.get(body["id"]) != body["token"]:
                return 403, {"ok": False, "reason": "not_yours"}
            self.rows = [r for r in rows if r["id"] != body["id"]]
            return self._done(body, {"ok": True})
        return 400, {"ok": False, "reason": "bad_request"}

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            head = (await reader.readuntil(b"\r\n\r\n")).decode("latin-1").split("\r\n")
            headers = {k.lower(): v for k, _, v in (line.partition(": ") for line in head[1:] if line)}
            body = await reader.readexactly(int(headers.get("content-length", "0")))
            method, path = head[0].split(" ")[:2]
            if method == "POST":
                status, data = self._answer(json.loads(body))
                sent = json.dumps(data).encode()
            elif path.endswith("/skeds-past.json"):
                self.past_gets += 1
                status = 404 if self.past is None else 200
                sent = json.dumps(self.past_board()).encode()
            else:
                self.gets.append((head[0], headers))
                status = 404 if self.rows is None else 200
                sent = self.raw if self.raw is not None else json.dumps(self.board()).encode()
            writer.write(
                f"HTTP/1.0 {status} X\r\nContent-Type: application/json\r\nContent-Length: {len(sent)}\r\n\r\n".encode()
                + sent
            )
            await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError, asyncio.CancelledError):
            pass
        finally:
            writer.close()


async def skeds_server() -> FakeSkeds:
    """A started fake sked server, stopped when the test is over."""
    server = await FakeSkeds().start()
    remember_stop(server.stop)
    return server
