"""The installation's secret token, which Sked's lines carry: made on first use and kept in the database."""

import secrets

from neoaprs.services.memory import Memory
from neoaprs.skeds import SKED_TOKEN, TOKEN


class InstallToken:
    def __init__(self, memory: Memory | None = None) -> None:
        self._memory = memory
        # without a memory it lasts as long as this object
        self._token: str | None = None

    async def __call__(self) -> str:
        """Return the token, 32 hex characters."""
        if self._token is None:
            kept = None if self._memory is None else await self._memory.setting(SKED_TOKEN)
            if kept is not None and TOKEN.fullmatch(kept):
                self._token = kept
            else:
                self._token = secrets.token_hex(16)
                if self._memory is not None:
                    await self._memory.put_settings({SKED_TOKEN: self._token})
        return self._token
