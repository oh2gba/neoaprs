"""Wire model of the topic `digi_log`: the latest packets the digipeater and the gateways dealt with."""

from collections.abc import Callable
from typing import Annotated, Any, Literal

from pydantic import Field

from neoaprs.digilog import DigiEntry, DigiLog
from .wirebase import CALL_ROOM, Call, Iso, PathText, _Model

GatewayCall = Annotated[str, Field(max_length=CALL_ROOM)]


class DigiLogRow(_Model):
    """A packet that asked for this station's digipeater or one of its gateways, and what became of it: repeated by a radio's digipeater on the radio that heard it, passed by a gateway from one radio to the other, or left unsent by a filter or a limit."""

    at: Iso = Field(description="when it was sent, or left unsent")
    kind: Literal["repeated", "passed", "filtered"] = Field(
        description="`repeated`: the radio's digipeater sent it again on the radio it was heard on (`heard_on` and `sent_on` are the same). `passed`: the gateway `gateway` sent it from `heard_on` to `sent_on`. `filtered`: it was left unsent, `reason` says why (by the digipeater of `sent_on` when `gateway` is empty, else by that gateway)"
    )
    heard_on: int = Field(ge=1, description="the radio it was heard on, by id")
    sent_on: int = Field(ge=1, description="the radio it was sent on, or would have been, by id")
    source: Call = Field(description="the station whose packet it is, as its frame says it (`OH2XYZ-9`)")
    path_in: PathText = Field(
        description="the path as heard, as TNC2 text: the last used hop marked with `*` (`OH2RCH-2*,WIDE1-1`); empty for none"
    )
    path_out: PathText = Field(description="the path as sent (`OH2GBA*,WIDE2-1`); empty for a filtered packet")
    what: Literal[
        "position",
        "weather",
        "status",
        "telemetry",
        "object",
        "item",
        "message",
        "ack",
        "reject",
        "bulletin",
        "query",
        "other",
        "unreadable",
    ] = Field(
        description="what the packet is: a `position`, a `weather` report, a `status`, `telemetry` (or its definitions), an `object` or `item`, a `message`, an `ack` or `reject`, a `bulletin` (or announcement, group or weather alert), a `query`, `other`, or `unreadable` (its information field could not be read)"
    )
    gateway: GatewayCall = Field(
        description="the gateway's call (`OH2GBA-12`) for a pass and a pass left unsent; empty for the digipeater"
    )
    reason: (
        Literal[
            "trapped",
            "internet",
            "duplicate",
            "position_soon",
            "position_still",
            "kind_soon",
            "station_full",
            "unreadable",
            "query",
            "for_us",
            "burst",
            "budget",
            "repeats",
            "share",
            "floor",
            "too_long",
            "busy",
            "displaced",
            "heard_again",
        ]
        | None
    ) = Field(
        description="null for a packet sent on as asked. For `repeated`: `trapped` its WIDEn-N asked for more hops than are repeated (`hops`): it was sent on once with our call and its path used up. For `filtered`, why: "
        "`internet` it came from the internet (TCPIP, TCPXX, a q-construct, or a third-party packet onto a slow radio); `unreadable` its information field could not be read; `duplicate` the same packet was on the air `sec` seconds ago; "
        "`position_soon` the station's last position went on `min` minutes ago and positions go on `every` minutes apart; `position_still` it moved less than `m` metres and its last position went on `min` minutes ago, `every` minutes for a station that stands still; "
        "`kind_soon` its last of this `kind` (`weather`, `status`, `telemetry`, `object`, `item`, `other`) went on `min` minutes ago, `every` minutes apart; `station_full` the station `call` has had its share of frames for now; "
        "`query` a query is answered by the station that hears it, not passed; `for_us` a message to one of this station's calls; `burst` the radio sent again the most it sends in a burst; `budget`, `repeats`, `share`, `floor` a slow radio's limits in 5 minutes (all frames, its repeats, a station's messages or acks, a station's other packets within the radio's floor); "
        "`too_long` the frame is too long for the radio; `busy` the radio was keyed or busy too long, or another frame waited for it; `displaced` a gateway's frame took its waiting place; `heard_again` another station's copy was heard first"
    )
    params: dict[str, int | str] = Field(
        description="the values of the reason's sentence, by name (numbers, and the call of `station_full`, the kind of `kind_soon`); empty for none"
    )

    @classmethod
    def of(cls, entry: DigiEntry) -> dict[str, Any]:
        return cls.row(entry, params=dict(entry.params))


def digi_topic(ring: DigiLog) -> tuple[Callable[[], dict[str, Any]], Callable[[str], dict[str, Any] | None]]:
    """Return the topic's whole value and one item by key, read from the ring."""

    def item(key: str) -> dict[str, Any] | None:
        entry = ring.entry(int(key)) if key.isdigit() else None
        return None if entry is None else DigiLogRow.of(entry)

    return lambda: {str(entry.id): DigiLogRow.of(entry) for entry in ring.entries()}, item
