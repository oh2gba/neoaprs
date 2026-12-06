"""Wire models of the topic `stations` and the commands that forget a station or ask its track."""

from typing import Literal

from pydantic import Field

from neoaprs.station import TRACK_MAX

from .wirebase import (
    Call,
    ExtensionValues,
    FrequencyValues,
    Iso,
    LocatorValues,
    MiceMessage,
    StormValues,
    _Command,
    _Message,
    _Model,
)


class WeatherValues(_Model):
    """One weather observation in metric units; each field is null where the report did not have it."""

    wind_dir: int | None = Field(description="the direction the wind blows from, degrees from north (0 to 360)")
    wind_kmh: float | None = Field(description="the sustained wind, km/h")
    gust_kmh: float | None = Field(description="the gust, km/h")
    temp_c: float | None = Field(description="degrees Celsius")
    humidity: int | None = Field(description="per cent (1 to 100)")
    pressure_hpa: float | None = Field(description="barometric pressure, hPa")
    rain_1h_mm: float | None = Field(description="rain in the last hour, mm")
    rain_24h_mm: float | None = Field(description="rain in the last 24 hours, mm")
    rain_today_mm: float | None = Field(description="rain since midnight, mm")
    luminosity: int | None = Field(description="W/m2")
    snow_mm: float | None = Field(description="snow in the last 24 hours, mm")


class TelemetryChannel(_Model):
    """One analog channel of a station's latest telemetry report."""

    name: str = Field(description="from the station's `PARM.` message, else `A1` to `A5`")
    unit: str = Field(description="from its `UNIT.` message; empty when it sent none")
    raw: float = Field(description="the value as it was sent (0 to 255)")
    value: float = Field(
        description="`a*raw^2 + b*raw + c` with the coefficients of its `EQNS.` message; the raw value when it sent none"
    )


class TelemetryBit(_Model):
    """One digital channel of a station's latest telemetry report."""

    name: str = Field(description="from the station's `PARM.` message, else `B1` to `B8`")
    on: bool = Field(description="the bit has the sense that its `BITS.` message gives (1 when there is none)")


class TelemetryValues(_Model):
    """A station's latest telemetry report with the definitions the station sent as messages (`PARM.`, `UNIT.`, `EQNS.`, `BITS.`) applied."""

    sequence: int | None = Field(description="the sequence number; null for the `MIC` of a Mic-E unit")
    channels: list[TelemetryChannel] = Field(description="the analog channels, as many as the report had (1 to 5)")
    bits: list[TelemetryBit] = Field(description="the digital channels, as many as the report had (up to 8)")
    project: str = Field(description="the project title of the `BITS.` message; empty when there is none")
    comment: str


class ReachValues(_Model):
    """How a station's latest packet from the internet got there, read from the q-construct of its APRS-IS path."""

    kind: Literal["igate", "app"] = Field(
        description="`igate`: an iGate heard it on the radio and put it on the internet (`qAR`, `qAO`); `app`: it was sent from the internet by an app or a program and never was on the air (`TCPIP*`, `qAC`, `qAS`, `qAX`)"
    )
    igate: str = Field(description="the call of the iGate that heard it; empty for `app`")
    hops: list[str] = Field(
        description="the digipeaters that repeated it on the radio before the iGate heard it, in order (`?` for one that put no call in); empty for a packet the iGate heard direct, and for `app`"
    )


class RouteMarkValues(_Model):
    """One route a packet of a station came by, which the map draws (a line, or none for `app` and for a packet heard direct)."""

    kind: Literal["rf", "gated", "igate", "app"] = Field(
        description="`rf`: heard on the radio, direct when `hops` is empty; `gated`: heard on the radio as a third-party packet that the iGate `gate` put on the air, `hops` the digipeaters that repeated the iGate's frame; "
        "`igate`: heard on the radio by the iGate `gate`, which put it on the internet, `hops` the digipeaters before it; `app`: sent from the internet, never on the air"
    )
    hops: list[str] = Field(description="the digipeaters in order, `?` for one that put no call in")
    gate: str = Field(description="the iGate of `gated` and `igate`; empty for the others")
    at: Iso = Field(description="when the packet was heard")
    lat: float | None = Field(
        description="where the station was when the packet was heard (the position it reported, else the one it had before); null when that is not known: the map takes its position now"
    )
    lon: float | None


class HeardOn(_Model):
    """What one radio heard of a station."""

    count: int = Field(
        ge=1, description="how many of the packets of the air (`rf`, `rf-gated` and `dummy` alike) came on the radio"
    )
    last_at: Iso | None = Field(description="when the latest of them did; null when that is not known")


class StationRow(_Model):
    """One station of the station book: who it is, where it was heard and how often. An object or an item is a row of its own, named by the object. The rows are the values of the topic `stations`
    (keyed by `call`): a station heard again is a `set` of its row, a station that is forgotten or pruned (or an object that was killed) a `del`. When our own position changes in the settings every
    row has a new distance and bearing, and the topic is told whole again."""

    call: str = Field(description="the call with its SSID, or the name of the object or item")
    kind: Literal["station", "object", "item"]
    reported_by: str = Field(description="who sent the report, for an object or an item; empty for a station")
    symbol_table: str = Field(
        description="`/` (primary), `\\` (alternate) or an overlay character 0-9, A-Z; empty until a position is heard"
    )
    symbol_code: str = Field(description="the character of the symbol in its table; empty until a position is heard")
    lat: float | None = Field(description="decimal degrees, south negative; null until a position is heard")
    lon: float | None = Field(description="decimal degrees, west negative; null until a position is heard")
    altitude_m: float | None
    course_deg: int | None
    speed_kmh: float | None
    first_heard: Iso
    last_heard: Iso
    last_position_at: Iso | None
    last_status: str = Field(description="the text of the latest status report")
    last_comment: str = Field(description="the comment of the latest position")
    packets: int = Field(
        description="how many packets of this station were received, whatever the channel (`heard_rf` + `heard_rf_gated` + `heard_is` + `heard_dummy`)"
    )
    heard_rf: int = Field(ge=0, description="how many of them were heard on the radio, direct or by digipeaters (`rf`)")
    heard_rf_gated: int = Field(
        ge=0,
        description="how many came on the radio as third-party packets: an iGate put what it heard on the internet on the air (`rf-gated`); counted, but never a route to send by",
    )
    heard_is: int = Field(
        ge=0, description="how many were received from APRS-IS over the internet (`is`); they were never on the air"
    )
    heard_dummy: int = Field(
        ge=0,
        description="how many were made up by the Dummy radio (`dummy`), the radio for trying the program with no radio; they work as the radio's do, and never go to the internet",
    )
    last_rf_at: Iso | None = Field(
        description="when a packet of the station was last heard on the radio (`rf`); null when none was"
    )
    last_rf_gated_at: Iso | None = Field(
        description="when a third-party packet of the station was last heard on the radio (`rf-gated`); null when none was"
    )
    last_is_at: Iso | None = Field(
        description="when a packet of the station was last received from the internet (`is`); null when none was"
    )
    last_dummy_at: Iso | None = Field(
        description="when a packet of the station was last made up by the Dummy radio (`dummy`); null when none was"
    )
    heard: dict[str, HeardOn] = Field(
        description="what each radio heard of the station, by the radio's id as text: how many packets of the air came on it and when the latest did; a radio that heard nothing of it has no entry"
    )
    snr: float | None = Field(
        description="the signal-to-noise ratio of the latest packet heard direct from the station whose radio measured one, dB (the Mercury modem and the Dummy Mercury radio do; a digipeater's copy and a third-party packet are another station's signal); null when none was"
    )
    rssi: float | None = Field(
        description="the received strength of that packet, dBm; null when its radio gave none (Mercury gives none)"
    )
    signal_at: Iso | None = Field(description="when that packet was heard; null until one with a reading was")
    position_via: Literal["rf", "rf-gated", "is", "dummy"] | None = Field(
        description="the channel of the packet that gave its position (the latest one wins); null for a station without a position and for our own"
    )
    packets_hour: int = Field(
        ge=0,
        description="how many of them were heard in the last hour (counted from the packets of the hour at the start and as they come; the row is told again each minute that it becomes fewer)",
    )
    device: str = Field(
        description='what the station runs, as the APRS device identification list names it ("Kenwood TH-D74", "APRSdroid"): by the destination call of its packets, or by the type code of a Mic-E packet; empty when unknown'
    )
    last_path: list[str] = Field(
        description="the digipeaters of the latest packet heard on the radio, the one that repeated it marked with `*`: the packet the radio that heard the station last (`last_path_radio`) heard last"
    )
    last_path_radio: int | None = Field(
        description="the radio whose latest packet `last_path` is (the radio that heard the station last, radio 1 on a tie), its id; null for a station no radio heard. After a restart a station a Mercury radio heard last shows that radio's path, direct"
    )
    last_route: str = Field(
        description="how the latest packet heard on the radio reached us (empty for a station known from the internet only): `direct`, `via OH2RCH-2`, `via OH2RCH-1 → OH2RCH-3` (the digipeaters that repeated it, in order, `?` for one that did not put its call in)"
    )
    heard_direct: int = Field(
        ge=0,
        description="how many packets came straight from the station (counted from the packets heard in this run and the latest 2000 the database kept)",
    )
    last_direct_at: Iso | None = Field(
        description="when a packet of the station was last heard direct (no digipeater repeated it, it was not a third-party packet), from the packets counted in `heard_direct`, on the radios that may carry a path; null for a station never heard direct"
    )
    last_direct_any_at: Iso | None = Field(
        description='when a packet of the station was last heard direct on any radio, a Mercury radio too (plan 6b: the green check, the map\'s ring and the "direct only" filter count any radio); null for a station never heard direct'
    )
    heard_via: list[tuple[str, int]] = Field(
        description="[the station we heard, packets] for each digipeater that repeated its packets, the most first; `?` stands for a hop that was an alias (WIDE1) and gave no call; the 8 most frequent routes are counted"
    )
    gated: int = Field(
        ge=0,
        description="how many third-party packets this station put on the air that we heard (an iGate wrapping what it took from the internet in a frame of its own; counted from the packets heard in this run and the latest 2000 the database kept, "
        "and for a station that is in the book); not `heard_rf_gated`, which counts the packets of this station that some iGate put on the air",
    )
    igate: bool = Field(description="a capabilities packet of the station said `IGATE`: it says it is an iGate")
    digi: Literal["fillin", "wide"] | None = Field(
        description="the station is a digipeater of this kind: `fillin` (it answers WIDE1-1 only) or `wide` (WIDEn-N too). What it was heard to do decides: seen as the hop that used up a WIDE2-N, or a hop after "
        "the first, it is wide; seen only replacing WIDE1-1, a fill-in; wide once seen, kept across a restart. Else its position says it: the digipeater symbol `#` with the overlay `1` (fill-in) or `S`, `W`, `L` (wide), "
        "or the words of its comment (`fill-in`, `WIDE1-1`, `W1`; `WIDEn-N`, `WIDE2`, `wide`). Null for a station that is no digipeater or whose kind is not known"
    )
    neo: bool = Field(
        description="the station runs NeoAPRS: its newest packet that says carried a destination call of NeoAPRS (`APZNEO`; for a third-party packet the inner one's, a Mic-E position says "
        "nothing), kept across a restart; true for our own station, false for an object or an item"
    )
    best_route: str = Field(
        description="the route most of its packets came by, as `last_route` writes it, direct included; empty until a packet was counted"
    )
    suggested_path: str | None = Field(
        description="the path to send by to reach it, the best route turned round: empty for direct, `OH2RCH-2` for one hop, `OH2RCH-3,OH2RCH-1` for `via OH2RCH-1 → OH2RCH-3`, the Default path of the radio that heard it last (`WIDE2-2` on Packet, `WIDE1-1` on LoRa and Packet on HF) when the best route "
        "has a hop with no call; null when no route is known (an object or item, or a station not heard since the packets were pruned)"
    )
    heard_path: str | None = Field(
        description="the path that has lately been heard to reach the station, which the first two attempts of a message to it go by when the operator has set no path of its own (the later ones go by `beacon/path`): "
        "empty for direct (at least 2 packets heard direct within 60 minutes), else the latest named route that at least 2 packets came by within 60 minutes, turned round, as `suggested_path` writes it "
        "(no hop without a call, no iGate, at most 3 digipeaters); null when there is none. Worked out when the row is sent, so a path that goes stale is told with the station's next row"
    )
    internet_reach: ReachValues | None = Field(
        description="how the latest packet of the station that came from the internet got there; null for a station none came from, and for one whose path does not say"
    )
    route_marks: list[RouteMarkValues] = Field(
        max_length=2,
        description="the route of the station's latest packet and the one before it that came another way (any channel, the newest first): what the map draws of its routes, and no others; "
        "empty for a station nothing is known of (our own, our objects)",
    )
    weather: WeatherValues | None = Field(
        description="the latest weather the station sent (a position with the weather symbol, or a positionless weather report); null for a station that sent none since the weather log began (or was made from the packets kept)"
    )
    weather_at: Iso | None = Field(description="when `weather` was heard; null as it is")
    telemetry: TelemetryValues | None = Field(
        description="the latest telemetry report of the station, scaled and named by the definitions it sent (read again from the latest packets at the start); null for a station that sent none"
    )
    telemetry_at: Iso | None = Field(description="when `telemetry` was heard; null as it is")
    locator: LocatorValues | None = Field(
        description="the Maidenhead locator of the station's latest status report (or Mic-E status text): where it says it is, to the square; null when it sent none"
    )
    extensions: ExtensionValues | None = Field(
        description="the PHG, RNG, DF or area data of the latest position of the station that had any (a position without them keeps the last); null while none had"
    )
    frequency: FrequencyValues | None = Field(
        description="the voice frequency the station gave last, in the comment of a position (or the name of an object) or in a status text; null when it gave none (not kept over a restart of the daemon for a station that does not send it again)"
    )
    storm: StormValues | None = Field(
        description="the storm data of the latest position of a storm object; null for anything else"
    )
    sign: str | None = Field(description="what a signpost object says (`55`); null for anything else")
    mice_message: MiceMessage | None = Field(
        description="the Mic-E message of the station's latest position (`en_route`), which the page names in its language; null for Off Duty and for any other position"
    )
    distance_km: float | None = Field(description="from our position, null for us and for a station without a position")
    bearing_deg: float | None = Field(
        description="the direction from our position, degrees from north; null as the distance is"
    )
    is_me: bool = Field(
        description="our own station: the row of the call in the settings, at the position in the settings"
    )
    own: bool = Field(
        description="an object or an item of ours, which we send (the topic `own_objects` has its values and its schedule): the map marks it as ours and the card has Edit and Kill in place of Forget; false for any other row"
    )
    can_message: bool = Field(
        description="a message can go to the station, and the card has a Message button: false for an object or an item, for our own station and for a station known only from the "
        "internet (`heard_is` > 0 and nothing on the radio: a message goes out by radio only); true for every other station, also one whose position says it takes none (`may_not_message`)"
    )
    may_not_message: bool = Field(
        description="the station's latest position says it takes no messages (it began with `!` or `/`, or was a Mic-E one whose comment begins with the type code `'`) and it never "
        "sent a message or an ack: the conversation says a message may not be read there"
    )
    radio_choice: int | None = Field(
        description="the radio the operator chose for messages to the station (`station_radio`), its id, while that radio is enabled; null for the daemon's choice (plan rule 3.2), and while the radio chosen is off"
    )
    radio_now: int | None = Field(
        description="the radio a message to the station goes out on now, its id: the choice while it is in force, else the radio the station's latest message to us came on direct within 30 minutes, "
        "else among the radios that heard it direct (not through a digipeater or an iGate) the one that did most recently within six hours, a local one (Packet, LoRa) before Mercury, else the one that did last; "
        "with no direct hearing the same by every packet of it; else the first radio that can send, in the order of the boxes; the email radio for the email gateway. Null for a station that takes no message and while there is no radio. A message on its way keeps its own "
        "(`radio_now` of its row). The page shows Route, the path and the radio's state of this radio"
    )
    replies: dict[str, str] = Field(
        description="the path a message or an ack of ours to the station goes by on each Mercury radio where it has no path of its own (`paths`) and its latest packet there came by a gateway, by the radio's id as text: the gateway, "
        "then the digipeaters it came by before the gateway in reverse, WIDE2-1 for a hop that names no digipeater and for the rest; calls separated by commas, without RFONLY; "
        "every other radio has no entry, and its messages go by the radio's path"
    )
    paths: dict[str, str] = Field(
        description="the path the operator set for the station on each radio (`set_station_path` with `radio`), by the radio's id as text: calls separated by commas, empty for direct; a radio with none set has no entry (radio 1's is `path` of the topic `station_prefs` too)"
    )
    text_max: int | None = Field(
        ge=0,
        description="the bytes of text a message to the station holds on the radio of `radio_now`, where its frame leaves room for fewer than a message may have (Mercury's 123 bytes with a reply path "
        "and RFONLY); null where the whole text fits, and for a station that takes no message",
    )
    text_room: int | None = Field(
        ge=0,
        description="the bytes of text a message to the station would hold on the radio of `radio_now` with no path; each address of a path (RFONLY too) takes `LIMITS.path.hopBytes` from it. "
        "Null where that radio has no frame limit, and for a station that takes no message",
    )
    track: list[tuple[Iso, float, float]] = Field(
        max_length=TRACK_MAX,
        description="the latest 50 positions, oldest first, as [time, lat, lon]; a new one only when the station moved more than 10 m or 5 minutes passed",
    )


class CallRoute(_Model):
    """How messages go to a call the station book does not hold (a conversation opened by its call), one with a radio chosen, a path set or RF only: the entries of the topic `call_routes`, as the station's row says them once it is heard."""

    radio_choice: int | None = Field(
        description="the radio the operator chose for messages to the call (`station_radio`), its id, while that radio is enabled; null for the daemon's choice"
    )
    radio_now: int | None = Field(
        description="the radio a message to the call goes out on now, its id: the choice while it is in force, else the first radio that can send (`unheard_radio` of `status`); null while there is none"
    )
    paths: dict[str, str] = Field(
        description="the path the operator set for the call on each radio, by the radio's id as text, as `paths` of a station's row"
    )
    text_max: int | None = Field(
        ge=0,
        description="the bytes of text a message to the call holds on the radio of `radio_now`, as `text_max` of a station's row; null where the whole text fits",
    )
    text_room: int | None = Field(
        ge=0,
        description="the bytes of text a message to the call would hold on the radio of `radio_now` with no path, as `text_room` of a station's row; null where that radio has no frame limit",
    )


class ForgetStation(_Command):
    """Removes a station from the station book (and its cache in the database) until it is heard again. Not our own station. Answered by the `del` of the row, or by an `error`."""

    cmd: Literal["forget_station"]
    call: Call


class ForgetAllStations(_Command):
    """A fresh start for what was heard: removes every station and every packet heard (and the weather of the stations), in the daemon and in its database. The station we are, the objects and bulletins we send, the messages, the
    settings and the maps stay, and so do the packets we sent. Answered by the stations' topic told whole, or by an `error`."""

    cmd: Literal["forget_all_stations"]


class StationTrack(_Command):
    """Asks for a station's track: the positions its row's `track` has, for a page that draws the trail or works out the speed of one station without reading the whole row. Answered with a `station_track` message to the
    page that asked, or an `error` `station.unknown` for a call the topic `stations` has no row of (with the internet hidden, a station known only from there). The track is as the row has it when the command is answered:
    a page that shows it asks again when the row changes."""

    cmd: Literal["station_track"]
    call: Call = Field(description="the station, as the topic `stations` keys it")


class StationTrackMsg(_Message):
    """The track of one station, the answer to `station_track`: what its row's `track` has now."""

    type: Literal["station_track"]
    call: str = Field(
        description="the station asked about: a page with several cards open tells the answers apart by it"
    )
    points: list[tuple[Iso, float, float]] = Field(
        max_length=TRACK_MAX,
        description="the latest 50 positions, oldest first, as [time, lat, lon]; a new one only when the station moved more than 10 m or 5 minutes passed; "
        "empty for a station that has sent no position",
    )
