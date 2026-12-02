"""Settings of the station's gateway: two radios that pass a packet whose path names the station's call.

Rows `pair/<low>/<high>/enabled`; at most one pair is on, the gateway.
"""

import logging
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from .coded import CodedError, Param
from .configtypes import boolean
from .radiospec import RadioSpec, log_name, transmits
from .radiotype import RadioId

log = logging.getLogger("neoaprs.pairsetting")

PAIR_FIELDS = ("enabled",)
_KEY = re.compile(r"pair/([1-9][0-9]{0,8})/([1-9][0-9]{0,8})/(enabled)")
_DEFAULT_TEXT = {"enabled": "false"}  # a pair with no row


@dataclass(frozen=True)
class PairSpec:
    """One pair of radios as its row says: ids (low < high) and whether it is the gateway."""

    low: RadioId
    high: RadioId
    enabled: bool = False

    def has(self, radio: RadioId) -> bool:
        return radio in (self.low, self.high)

    def other(self, radio: RadioId) -> RadioId:
        return self.high if radio == self.low else self.low


@dataclass(frozen=True)
class PairFields:
    """The field of `Config` that the pairs' rows are."""

    pairs: tuple[PairSpec, ...] = ()  # pairs with a stored row, by (low, high)


class PairError(CodedError):
    """A pair's value that a save refuses; `key` is the setting it is about."""

    def __init__(self, text: str, code: str, *, key: str, **params: Param) -> None:
        super().__init__(text, code, **params)
        self.key = key


def pair_key(a: RadioId, b: RadioId, field: str = "enabled") -> str:
    return f"pair/{min(a, b)}/{max(a, b)}/{field}"


def pair_key_of(key: str) -> tuple[RadioId, RadioId, str] | None:
    """Return (low, high, field) a pair key names; None if it is no pair key."""
    found = _KEY.fullmatch(key)
    if found is None or int(found[1]) >= int(found[2]):
        return None
    return int(found[1]), int(found[2]), found[3]


def default_of(key: str) -> str:
    found = pair_key_of(key)
    return "" if found is None else _DEFAULT_TEXT[found[2]]


def pairs_from_rows(rows: Mapping[str, str]) -> tuple[PairSpec, ...]:
    """Return the pairs that have a row among the station's rows; a wrong value is logged."""
    found: dict[tuple[RadioId, RadioId], PairSpec] = {}
    for key, text in rows.items():
        if (named := pair_key_of(key)) is None:
            continue
        low, high, _ = named
        try:
            found[(low, high)] = PairSpec(low, high, boolean(text))
        except ValueError as e:
            found[(low, high)] = PairSpec(low, high)
            log.warning("%s: %s; the default false is used", key, e)
    return tuple(found[pair] for pair in sorted(found))


def rows_of(pairs: Iterable[PairSpec]) -> dict[str, str]:
    return {pair_key(spec.low, spec.high): "true" if spec.enabled else "false" for spec in pairs}


def changed_rows(before: Iterable[PairSpec], after: Iterable[PairSpec]) -> dict[str, str]:
    """Return the rows of `after` that differ from `before` (a missing pair counts as default)."""
    was = rows_of(before)
    return {key: text for key, text in rows_of(after).items() if was.get(key, default_of(key)) != text}


def pair_of(pairs: Iterable[PairSpec], a: RadioId, b: RadioId) -> PairSpec:
    low, high = min(a, b), max(a, b)
    return next((spec for spec in pairs if (spec.low, spec.high) == (low, high)), PairSpec(low, high))


def gateway(pairs: Iterable[PairSpec]) -> PairSpec | None:
    """Return the station's gateway: the first pair that is on, or None."""
    return next((spec for spec in pairs if spec.enabled), None)


def newly_on(before: Iterable[PairSpec], after: Iterable[PairSpec]) -> PairSpec | None:
    """Return the gateway of `after` when it is another than that of `before`, else None."""
    was, now = gateway(before), gateway(after)
    return now if now is not None and (was is None or (was.low, was.high) != (now.low, now.high)) else None


def may_pair(a: RadioSpec, b: RadioSpec) -> bool:
    """Return whether two live transmitting radios, both Dummy or both real, may form a pair."""
    return (
        a.id != b.id
        and not a.removed
        and not b.removed
        and transmits(a)
        and transmits(b)
        and a.rtype.dummy == b.rtype.dummy
    )


def offered(radios: Iterable[RadioSpec]) -> list[tuple[RadioId, RadioId]]:
    specs = sorted((spec for spec in radios if not spec.removed), key=lambda spec: spec.id)
    return [(a.id, b.id) for i, a in enumerate(specs) for b in specs[i + 1 :] if may_pair(a, b)]


def pair_values(radios: Iterable[RadioSpec], pairs: Iterable[PairSpec]) -> dict[str, str]:
    """Return the key of every pair the radios may form, with the stored text or the default."""
    stored = tuple(pairs)
    return rows_of(pair_of(stored, low, high) for low, high in offered(radios))


def pair_defaults(radios: Iterable[RadioSpec]) -> dict[str, str]:
    return rows_of(PairSpec(low, high) for low, high in offered(radios))


def own_calls(station_call: str) -> tuple[str, ...]:
    """Return the station's own calls: its call, which is also the gateway's."""
    return (station_call,) if station_call else ()


def _checked_radios(key: str, radios: Sequence[RadioSpec], low: RadioId, high: RadioId) -> None:
    specs = [spec for id in (low, high) for spec in radios if spec.id == id]
    for spec in specs:
        if not transmits(spec):
            name = log_name(spec, radios)
            raise PairError(f"{key}: radio {name} only receives", "pair.receive_only", key=key, name=name)
    if len({spec.rtype.dummy for spec in specs}) > 1:
        raise PairError(f"{key}: a Dummy radio and a real one make no gateway", "pair.dummy_and_real", key=key)


def with_pair_values(
    radios: Sequence[RadioSpec], pairs: tuple[PairSpec, ...], values: Mapping[str, str]
) -> tuple[PairSpec, ...]:
    """Return `pairs` with these pair keys put in, checked; raise PairError for a refusal.

    A pair turned on is the gateway: every other pair is turned off."""
    found = {(spec.low, spec.high): spec for spec in pairs}
    turned_on: list[tuple[RadioId, RadioId]] = []
    for key, text in values.items():
        if (part := pair_key_of(key)) is None:
            raise PairError(f"{key}: no such pair setting", "setting.unknown", key=key)
        low, high, _ = part
        try:
            on = boolean(text)
        except CodedError as e:
            raise PairError(f"{key}: {e}", e.code, key=key, **e.params) from None
        if on:
            _checked_radios(key, radios, low, high)
            turned_on.append((low, high))
        found[(low, high)] = PairSpec(low, high, on)
    if len(turned_on) > 1:
        key = pair_key(*turned_on[1])
        raise PairError(f"{key}: a station has one gateway", "failed", key=key)
    for pair in found:
        if turned_on and pair != turned_on[0] and found[pair].enabled:
            found[pair] = replace(found[pair], enabled=False)
    stored = {(spec.low, spec.high) for spec in pairs}
    return tuple(found[pair] for pair in sorted(found) if pair in stored or found[pair] != PairSpec(*pair))


def without_radio(pairs: Iterable[PairSpec], radio: RadioId) -> tuple[PairSpec, ...]:
    return tuple(spec for spec in pairs if not spec.has(radio))
