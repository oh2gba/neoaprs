"""The registration of the project's server (server/neo/private/registration.php and api/v1/register.php)
for the fake servers of Sked and Neo: not required until `required`, then a write of an installation the
owner has not approved is refused with `register`, and `register.php` keeps and tells the states."""

from typing import Any

REGISTER_PATH = "/api/v1/register.php"


class FakeRegistrar:
    def __init__(self) -> None:
        self.required = False
        self.states: dict[str, str] = {}  # installation id -> asked, approved or refused
        self.asks: list[dict[str, Any]] = []

    def write(self, installation: object) -> tuple[int, dict[str, Any]] | None:
        """The refusal of a write, or None when it is taken."""
        state = self.states.get(str(installation), "none")
        if not self.required or state == "approved":
            return None
        return 403, {"ok": False, "reason": "register", "registration": state}

    def answer(self, body: dict[str, Any]) -> tuple[int, dict[str, Any]]:
        self.asks.append(body)
        if not self.required:
            return 200, {"ok": True, "registration": "not_needed"}
        ident = str(body.get("installation"))
        if body.get("action") != "state":
            self.states.setdefault(ident, "asked")
        return 200, {"ok": True, "registration": self.states.get(ident, "none")}
