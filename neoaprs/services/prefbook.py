"""Operator preferences per station: a path of its own, Radio only, and an alert.

A station with no part set has no entry. `Pref.path` is radio 1's path; other radios' paths
are kept through a `PathLog`. An empty path means DIRECT, which differs from none set."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from typing import Protocol

from neoaprs.ax25 import MAX_PATH
from neoaprs.bulletin import board_slot
from neoaprs.callsign import normal_name
from neoaprs.clock import Clock, utcnow
from neoaprs.config import Config
from neoaprs.crossrule import shortened
from neoaprs.message import EMAIL_GATEWAY, MessagingError, normal_path, path_choice
from neoaprs.messagelog import MessageLog
from neoaprs.pref import ALERT_KM_MAX, ALERT_KM_MIN, Alert, Pref
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, RadioId, RadioTypeError
from neoaprs.radiotypes import recommended_path
from neoaprs.learnedpath import LEARNED_ATTEMPTS, bare, heard_route, marks, wide_path, with_marks
from neoaprs.route import Deliveries, rf_only_path
from neoaprs.signal import Signal


log = logging.getLogger("neoaprs.messaging")

# How long the path that last got an ack is the start on a Mercury radio, whose link ages; a Packet radio keeps it.
ACKED_PATH_MERCURY_SEC = 3600


def _by_gateway(spec: RadioSpec) -> bool:
    """Return whether what is sent on the radio to a station goes back the way of the gateway its packets
    came by (a Mercury radio's)."""
    return spec.kind == "hf"


def _recommended(spec: RadioSpec) -> str:
    """Return the path the radio's type, or its kind for an unknown type, recommends."""
    try:
        return spec.rtype.recommended_path
    except RadioTypeError:
        return recommended_path(spec.kind)


class PathLog(Protocol):
    """Storage for per-radio paths; a write returns whether it was kept."""

    # call -> radio id -> comma-separated path, empty for direct
    async def paths(self) -> dict[str, dict[RadioId, str]]: ...
    async def save_path(self, call: str, radio: RadioId, path: str) -> bool: ...
    async def forget_path(self, call: str, radio: RadioId) -> bool: ...


class PrefBook:
    def __init__(
        self,
        messagelog: MessageLog,
        config: Callable[[], Config],
        heard: Callable[[str, RadioId], Deliveries | None] = lambda call, radio: None,
        clock: Clock = utcnow,
        *,
        paths: PathLog | None = None,
        gateway: Callable[[str, RadioId], tuple[str, ...]] = lambda call, radio: (),
    ) -> None:
        self._log = messagelog
        self._path_log = paths
        # paths of radios other than radio 1, by radio and call
        self._on: dict[RadioId, dict[str, tuple[str, ...]]] = {}
        self._config = config
        self._heard = heard
        self._clock = clock
        self._gateway = gateway
        self._own: dict[str, Pref] = {}
        # by (call, radio): the path of the attempt the station last acked, and when
        self._acked: dict[tuple[str, RadioId], tuple[tuple[str, ...], datetime]] = {}
        # a change reads the entry and writes it back; two at once must not lose one
        self._lock = asyncio.Lock()
        self.changed: Signal[[str, Pref | None]] = Signal("prefs_changed")
        self.path_changed: Signal[[str, RadioId]] = Signal("prefs_path_changed")

    async def load(self) -> None:
        self._own = {
            call: Pref(None if path is None else normal_path(path), rf_only, alert)
            for call, (path, rf_only, alert) in (await self._log.prefs()).items()
        }
        self._on = {}
        for call, by_radio in (await self._path_log.paths() if self._path_log is not None else {}).items():
            for radio_id, path in by_radio.items():
                # radio 1's path is already in the entry
                if radio_id != FM_ID:
                    self._on.setdefault(radio_id, {})[call] = normal_path(path)

    # ---- what there is
    def all(self) -> dict[str, Pref]:
        """Return the entries by call; an entry's path is radio 1's."""
        return dict(self._own)

    def paths(self, radio_id: RadioId = FM_ID) -> dict[str, tuple[str, ...]]:
        """Return the paths set on the radio, by call."""
        if radio_id != FM_ID:
            return dict(self._on.get(radio_id, {}))
        return {call: pref.path for call, pref in self._own.items() if pref.path is not None}

    def path_on(self, call: str, radio_id: RadioId) -> tuple[str, ...] | None:
        """Return the path set for the normalised call on the radio, or None."""
        if radio_id != FM_ID:
            return self._on.get(radio_id, {}).get(call)
        own = self._own.get(call)
        return None if own is None else own.path

    def path_for(self, call: str, attempt: int | None = None, radio_id: RadioId = FM_ID) -> tuple[str, ...]:
        """Return the path for what is sent to the station on the radio: attempt n of a message, or an ack or
        answer (None).

        Order: the station's own path; the learned route (attempts 1 and 2, acks and answers); the wide path.
        The marks of the radio's Path stay, the station's Radio only adds RFONLY. Raise MessagingError if too long."""
        try:
            key = normal_name(call)
            own, path = self._own.get(key), self.path_on(key, radio_id)
        except ValueError:
            key, own, path = "", None, None
        if path is None:
            path = self._chosen(key, attempt, radio_id)
        if own is None or radio_id not in own.rf_only:
            return path
        added = rf_only_path(path)
        if len(added) > MAX_PATH:
            raise MessagingError(
                f"path too long for Radio only: {len(path)} digipeaters and RFONLY make more than the {MAX_PATH} a path may have",
                "path.too_long_rf_only",
                count=len(path),
                max=MAX_PATH,
            )
        return added

    def _chosen(self, key: str, attempt: int | None, radio_id: RadioId) -> tuple[str, ...]:
        """Return the path for a station with none of its own on the radio."""
        radio_path = self._radio_path(radio_id)
        board = key in ("", EMAIL_GATEWAY) or board_slot(key) is not None
        learned = None if board else self.learned(key, radio_id, heard_first=attempt is None)
        if learned is None:
            return radio_path
        if attempt is not None and attempt > LEARNED_ATTEMPTS:
            spec = self._config().radio(radio_id)
            path = wide_path(radio_path, learned, spec is not None and _by_gateway(spec))
        else:
            path = learned
        added = with_marks(path, marks(radio_path))
        return added if len(added) <= MAX_PATH else path

    def learned(self, call: str, radio_id: RadioId, heard_first: bool = False) -> tuple[str, ...] | None:
        """Return the learned route to the normalised call on the radio: the path that last got an ack, else the way
        the station's packets come, turned round (() direct); None when there is none. An ack, `heard_first`,
        goes back the way the station's packets come before the path that last got an ack."""
        spec = self._config().radio(radio_id)
        mercury = spec is not None and _by_gateway(spec)
        now = self._clock()
        if heard_first and (route := heard_route(self._heard(call, radio_id), now)) is not None:
            return route
        if (kept := self._acked.get((call, radio_id))) is not None:
            if not mercury or 0 <= (now - kept[1]).total_seconds() < ACKED_PATH_MERCURY_SEC:
                return kept[0]
            del self._acked[(call, radio_id)]
        route = heard_route(self._heard(call, radio_id), now)
        if route is None and mercury:
            route = self._gateway(call, radio_id) or None
        return route

    def note_acked(self, call: str, radio_id: RadioId, path: tuple[str, ...], at: datetime) -> None:
        """Keep the path of the attempt the station acked at `at` on the radio, unless a later one is kept: the next
        message to it starts on it."""
        try:
            key = normal_name(call)
        except ValueError:
            return
        kept = self._acked.get((key, radio_id))
        if key != EMAIL_GATEWAY and self.path_on(key, radio_id) is None and (kept is None or kept[1] <= at):
            self._acked[(key, radio_id)] = (bare(path), at)

    def way_back(self, call: str, radio_id: RadioId) -> tuple[str, ...]:
        """Return the learned route to the station on a Mercury radio while it has no path of its own there; () for
        none."""
        spec = self._config().radio(radio_id)
        try:
            key = normal_name(call)
        except ValueError:
            return ()
        if spec is None or not _by_gateway(spec) or self.path_on(key, radio_id) is not None:
            return ()
        return self.learned(key, radio_id) or ()

    def short_path(self, call: str, radio_id: RadioId) -> tuple[str, ...] | None:
        """Return the shorter reply path a message too long for `path_for`'s takes on a Mercury radio:
        the gateway and WIDE2-1. None where there is none, or a path is set."""
        if (spec := self._config().radio(radio_id)) is None or not _by_gateway(spec):
            return None
        try:
            key = normal_name(call)
        except ValueError:
            return None
        if self.path_on(key, radio_id) is not None:
            return None
        short = shortened(self.learned(key, radio_id) or ())
        own = self._own.get(key)
        return rf_only_path(short) if short is not None and own is not None and radio_id in own.rf_only else short

    def _radio_path(self, radio_id: RadioId) -> tuple[str, ...]:
        """Return the radio's own path for a station with none set (the default one if empty)."""
        config = self._config()
        spec = None if radio_id == FM_ID else config.radio(radio_id)
        if spec is None:
            return config.path_calls(FM_ID)
        chosen = path_choice(str(spec.value("path")))
        return (
            tuple(c for c in (_recommended(spec) or config.default_path).split(",") if c) if chosen is None else chosen
        )

    # ---- the path
    async def set_path(self, call: str, path: str, radio_id: RadioId = FM_ID) -> tuple[str, ...]:
        """Set the station's path (1 to 8 calls, or DIRECT) on the radio; an empty path clears it.

        Raise MessagingError if the path is invalid or cannot be kept."""
        try:
            key, calls = normal_name(call), path_choice(path)
        except ValueError as e:
            raise MessagingError.of(e) from None
        self._acked.pop((key, radio_id), None)
        if calls is None:
            await self.clear_path(call, radio_id)
            return ()
        if radio_id != FM_ID:
            await self._keep_on(radio_id, key, calls)
        else:
            await self._change(key, lambda pref: replace(pref, path=calls), "the path could not be kept", quiet=False)
        return calls

    async def clear_path(self, call: str, radio_id: RadioId = FM_ID) -> None:
        """Remove the station's own path on the radio; a station without one is not an error."""
        try:
            key = normal_name(call)
        except ValueError as e:
            raise MessagingError.of(e) from None
        self._acked.pop((key, radio_id), None)
        if radio_id != FM_ID:
            await self._keep_on(radio_id, key, None)
        else:
            await self._change(key, lambda pref: replace(pref, path=None), "the path could not be removed", quiet=True)

    async def _keep_on(self, radio_id: RadioId, key: str, calls: tuple[str, ...] | None) -> None:
        """Store, then hold, the path on a radio other than radio 1; None removes it."""
        async with self._lock:
            if calls is None and key not in self._on.get(radio_id, {}):
                return
            if self._path_log is None:
                raise MessagingError(
                    f"the path on radio {radio_id} could not be kept: there is nowhere to keep a path but radio 1's",
                    "failed",
                )
            if not await (
                self._path_log.forget_path(key, radio_id)
                if calls is None
                else self._path_log.save_path(key, radio_id, ",".join(calls))
            ):
                raise MessagingError(
                    f"the path could not be {'removed' if calls is None else 'kept'}: the database is not open",
                    "failed",
                )
            if calls is None:
                del self._on[radio_id][key]
            else:
                self._on.setdefault(radio_id, {})[key] = calls
            self.path_changed.emit(key, radio_id)

    # ---- RF only
    async def set_rf_only(self, call: str, on: bool, radio_id: RadioId = FM_ID) -> None:
        """Make what is sent to the station on the radio RF only, or not.

        Raise MessagingError for an invalid call or the email gateway."""
        try:
            key = normal_name(call)
        except ValueError as e:
            raise MessagingError.of(e) from None
        if on and key == EMAIL_GATEWAY:
            raise MessagingError(
                f"{EMAIL_GATEWAY} cannot be Radio only: the email gateway is on the internet",
                "station.email_rf_only",
                call=EMAIL_GATEWAY,
            )
        await self._change(
            key,
            lambda pref: replace(pref, rf_only=pref.rf_only | {radio_id} if on else pref.rf_only - {radio_id}),
            "Radio only could not be kept",
            quiet=not on,
        )

    # ---- the alert
    async def set_alert(self, call: str, alert: Alert) -> None:
        """Set when to alert the operator about the station; an alert watching nothing removes it.

        Raise MessagingError for an invalid call or a distance outside ALERT_KM_MIN..MAX."""
        try:
            key = normal_name(call)
        except ValueError as e:
            raise MessagingError.of(e) from None
        if alert.within_km is not None and not ALERT_KM_MIN <= alert.within_km <= ALERT_KM_MAX:
            raise MessagingError(
                f"the distance of an alert is {ALERT_KM_MIN} to {ALERT_KM_MAX} km, not {alert.within_km}",
                "alert.km_range",
                km=alert.within_km,
                min=ALERT_KM_MIN,
                max=ALERT_KM_MAX,
            )
        await self._change(
            key,
            lambda pref: replace(pref, alert=alert if alert.any else None),
            "the alert could not be kept",
            quiet=not alert.any,
        )

    async def _change(self, key: str, make: Callable[[Pref], Pref], failure: str, quiet: bool) -> None:
        """Store, then hold, the entry `make` returns; an empty entry is removed.

        With `quiet`, clearing what is not set emits nothing."""
        async with self._lock:
            before = self._own.get(key)
            after = make(before or Pref())
            if quiet and after == (before or Pref()):
                return
            empty = after == Pref()
            saved = await (
                self._log.forget_pref(key)
                if empty
                else self._log.save_pref(
                    key, None if after.path is None else ",".join(after.path), after.rf_only, after.alert
                )
            )
            if not saved:
                raise MessagingError(f"{failure}: the database is not open", "failed")
            if empty:
                del self._own[key]
                await self._keep_others(key)
            else:
                self._own[key] = after
            self.changed.emit(key, None if empty else after)
            if (before or Pref()).path != after.path:
                self.path_changed.emit(key, FM_ID)

    async def _keep_others(self, key: str) -> None:
        """Save the paths on other radios again if forgetting the entry dropped them."""
        held = [(radio_id, on[key]) for radio_id, on in self._on.items() if key in on]
        if not held or self._path_log is None:
            return
        kept = (await self._path_log.paths()).get(key, {})
        for radio_id, calls in held:
            if radio_id not in kept and not await self._path_log.save_path(key, radio_id, ",".join(calls)):
                log.warning(
                    "the path of %s on radio %s was lost with its other preferences: it could not be kept again",
                    key,
                    radio_id,
                )
                del self._on[radio_id][key]
                self.path_changed.emit(key, radio_id)
