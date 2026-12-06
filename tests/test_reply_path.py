"""The reply path: a message or ack of ours on a Mercury radio goes by the gateway the station's latest
packet on that radio came by, else by the radio's own path, WIDE1-1 by default (services/radioset.py
`reply_path_on`, prefbook.py `path_for`, app.py).
"""

from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from neoaprs import ax25, pairsetting
from neoaprs.app import Services
from neoaprs.aprsparse import parse
from neoaprs.clock import utc
from neoaprs.config import Config
from neoaprs.packet import RF_GATED, ThirdParty
from neoaprs.message import MessagingError
from neoaprs.messagelog import MessageLog
from neoaprs.packet import Message, Packet
from neoaprs.pairsetting import PairSpec
from neoaprs.radiospec import RadioSpec
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.radiotypes import type_of
from neoaprs.services.answers import Answers
from neoaprs.services.common import our_frame
from neoaprs.services.queries import Queries
from neoaprs.services.radioset import path_on, reply_path_on
from neoaprs.stationbook import StationBook
from tests.support.env import remember_stop, until
from tests.support.stubtnc import StubTnc
from tests.support.seamshapes import frozen_air
from tests.support.storedb import log_at
from tests.test_messaging import LineAir, Rig, with_hf
from tests.test_queries import Rig as QueriesRig

STATION = "OH3ABC-9"
GATEWAY = "OH2GBA-12"
LORA_ID = 3
T0 = utc(2026, 11, 19, 12, 0, 0)


class GatewayRig(Rig):
    """The messaging rig with a station on HF, a station book that heard it there, and the app's own
    way of reading it (`Services._gateway_path`)."""

    def __init__(self, log: MessageLog, clock: object, **changes: object) -> None:
        super().__init__(log, clock, hf_enabled=True, station_call="OH3XYZ", **changes)  # type: ignore[arg-type]
        self.hf = with_hf(self, self.radios)
        self.radios.hf_stations = (STATION,)
        self.book = StationBook(self.clock)
        app = SimpleNamespace(stationbook=self.book, config=self.config)
        self.prefs._gateway = lambda call, radio: Services._gateway_path(app, call, radio)  # type: ignore[arg-type]
        self.prefs._path_log = log  # paths on radios other than radio 1, as the app keeps them
        self.app = app

    def hear(self, path: str, radio: int = HF_ID, source: str = STATION) -> None:
        """A packet of the station was heard on the radio by the path (the TNC2 form: a star on the
        last hop that repeated it)."""
        self.clock.advance(1)
        info = b">status"
        hops = tuple(path.split(",")) if path else ()
        self.book.take(
            Packet(
                self.clock(),
                "in",
                b"",
                source,
                "APRS",
                hops,
                info,
                parse(info, source, "APRS", self.clock()),
                radio_id=radio,
            )
        )  # type: ignore[arg-type]


@pytest.fixture
async def rig(tmp_path: Path) -> GatewayRig:
    log, _, clock = await log_at(tmp_path, MessageLog)
    r = GatewayRig(log, clock)
    await r.start()
    return r


async def sent_path(rig: GatewayRig, text: str = "Moi") -> str:
    await rig.m.send(STATION, text)
    return rig.hf.sent[-1].path_text


@pytest.mark.parametrize(
    ("heard", "reply"),
    [
        ("OH2GBA-12*", "OH2GBA-12"),
        ("OH2RCH-2*,OH2GBA-12*", "OH2GBA-12,OH2RCH-2"),
        ("OH2GBA*,OH2GBA-12*", "OH2GBA-12,OH2GBA"),
        ("OH2GBA-2*,OH2GBA-12*", "OH2GBA-12,OH2GBA-2"),
        ("WIDE1*,OH2GBA-12*", "OH2GBA-12,WIDE2-1"),
        ("", "WIDE1-1"),
        ("WIDE1*", "WIDE1-1"),
        ("OH2GBA-12*,WIDE1-1", "OH2GBA-12"),
        ("OH2RDK-7,OH2RCH-2,OH2GBA-15*,RFONLY", "OH2GBA-15,OH2RCH-2,OH2RDK-7"),
    ],
    ids=[
        "alone",
        "via-digi",
        "digi-without-ssid",
        "own-hill-digi",
        "wide-first",
        "direct",
        "alias-last",
        "unused-after",
        "two-digis",
    ],
)
async def test_a_message_on_hf_goes_by_the_gateway_the_stations_latest_packet_came_by_else_by_the_radios_path(
    rig: GatewayRig, heard: str, reply: str
) -> None:
    rig.hear(heard)
    assert await sent_path(rig) == reply


async def test_a_station_never_heard_on_hf_gets_the_radios_path_there(rig: GatewayRig) -> None:
    rig.hear("OH2RCH-2*,OH2GBA-12*", radio=FM_ID)
    assert await sent_path(rig) == "WIDE1-1", "what FM heard is not how the station reaches us on HF"


async def test_the_latest_packet_on_hf_is_the_route_now(rig: GatewayRig) -> None:
    rig.hear("OH2GBA-12*")
    rig.clock.advance(3 * 3600)
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    assert await sent_path(rig) == "OH2GBA-12,OH2RCH-2", "no age limit, the latest packet counts"
    rig.clock.advance(timedelta(days=2).total_seconds())
    assert await sent_path(rig, "later") == "OH2GBA-12,OH2RCH-2"


async def test_a_last_hop_that_is_one_of_our_own_calls_gives_the_radios_path(rig: GatewayRig) -> None:
    rig.app.config = rig.config = replace(rig.config, pairs=(PairSpec(FM_ID, HF_ID, True),), station_call="OH2GBA")
    rig.hear("OH2GBA*")
    assert await sent_path(rig) == "WIDE1-1", "our own call is no gateway to reply by"


async def test_an_rf_only_station_gets_rfonly_after_a_reply_path_and_nothing_after_none(rig: GatewayRig) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear("OH2GBA-12*")
    assert await sent_path(rig) == "OH2GBA-12,RFONLY"


async def test_an_rf_only_station_heard_direct_on_hf_gets_the_radios_path_and_rfonly(rig: GatewayRig) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear("")
    assert await sent_path(rig) == "WIDE1-1,RFONLY"
    assert rig.prefs.path_for(STATION, None, HF_ID) == ("WIDE1-1", "RFONLY")


async def test_an_rf_only_station_never_heard_on_hf_gets_the_radios_path_and_rfonly_there_too(rig: GatewayRig) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    assert rig.book.get(STATION) is None
    assert await sent_path(rig) == "WIDE1-1,RFONLY"


async def test_the_ack_of_a_message_that_came_rf_only_goes_rf_only_and_of_one_that_did_not_without(
    rig: GatewayRig,
) -> None:
    rig.hear("")
    rig.m.on_packet(replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12"), path=("RFONLY",), radio_id=HF_ID))
    rig.m.on_packet(replace(rig.heard(STATION, "OH3XYZ", "Toinen", "13"), path=(), radio_id=HF_ID))
    assert [(f.path_text, f.info) for f in rig.hf.sent] == [
        ("WIDE1-1,RFONLY", f":{STATION:<9}:ack12".encode()),
        ("WIDE1-1", f":{STATION:<9}:ack13".encode()),
    ]


async def test_the_ack_of_a_message_an_igate_put_on_the_air_takes_no_rfonly_from_the_igates_own_path(
    rig: GatewayRig,
) -> None:
    """The outer path of a third-party packet is the iGate's frame; its NOGATE or RFONLY says nothing of
    the message, and an ack sent RF only would never get back to the internet sender."""
    rig.hear("")
    heard = replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12"), radio_id=HF_ID)
    gated = replace(
        heard,
        source="OH2IGT",
        path=("NOGATE",),
        third_party=ThirdParty(STATION, "APRS", ("TCPIP", "OH2IGT*")),
        via=RF_GATED,
    )
    rig.m.on_packet(gated)
    assert [f.path_text for f in rig.hf.sent] == ["WIDE1-1"] and rig.hf.sent[0].info == f":{STATION:<9}:ack12".encode()


async def test_the_ack_of_a_message_heard_on_hf_goes_back_by_the_gateway(rig: GatewayRig) -> None:
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    packet = replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12"), radio_id=HF_ID)
    rig.m.on_packet(packet)
    assert [f.path_text for f in rig.hf.sent] == ["OH2GBA-12,OH2RCH-2"] and rig.hf.sent[
        0
    ].info == f":{STATION:<9}:ack12".encode()


async def test_an_ack_that_waited_is_made_with_the_path_at_its_flush(rig: GatewayRig) -> None:
    rig.hear("OH2GBA-12*")
    rig.hf.held = "the channel is busy"
    rig.m.on_packet(replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12"), radio_id=HF_ID))
    assert rig.hf.sent == []
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    rig.hf.held = ""
    await rig.pass_time(3)
    assert [f.path_text for f in rig.hf.sent][:1] == ["OH2GBA-12,OH2RCH-2"], "the path is the one of the flush"


async def test_the_longest_message_with_a_two_hop_reply_path_and_rfonly_leaves_hf_room_for_the_longest_reply_ack(
    rig: GatewayRig,
) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    with pytest.raises(MessagingError) as refused:
        await rig.m.send(STATION, "x" * 67)
    assert refused.value.params == {"length": 124, "max": 123, "cut": 1}, (
        "the frame and the five characters of the longest reply-ack number"
    )
    await rig.m.send(STATION, "x" * 66)
    frame = rig.hf.sent[-1]
    assert frame.path_text == "OH2GBA-12,OH2RCH-2,RFONLY" and len(ax25.encode(frame)) == 118


async def test_the_text_room_of_a_message_on_hf_is_what_the_frame_leaves_and_none_where_the_whole_text_fits(
    rig: GatewayRig,
) -> None:
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    assert rig.m.text_max(STATION) is None, "67 characters fit by the gateway and the digipeater"
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    assert rig.m.text_max(STATION) == 66, "RFONLY's 7 bytes leave room for 66"
    await rig.m.send(STATION, "x" * 66)
    rig.hear("OH2GBA-12*")
    assert rig.m.text_max(STATION) is None
    assert rig.m.text_max("OH2FM") is None, "a radio with no frame limit"


async def test_a_message_accepted_for_hf_still_fits_when_it_carries_a_five_character_reply_ack(rig: GatewayRig) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    rig.m.on_packet(replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12345", reply=""), radio_id=HF_ID))
    sent = await rig.m.send(STATION, "x" * 66)
    await until(lambda: rig.hf.sent[-1].info.endswith(b"{01}12345"))
    assert len(ax25.encode(rig.hf.sent[-1])) == 123 and rig.state(sent.id).state == "sending", (
        "the attempt with the reply-ack is the last that fits, and nothing fails"
    )


async def test_a_beacon_or_an_object_on_hf_goes_by_the_radios_path_and_a_path_given_is_taken(rig: GatewayRig) -> None:
    rig.hear("OH2GBA-12*")
    spec = rig.config.radio(HF_ID)
    assert spec is not None
    air = frozen_air(spec)
    assert reply_path_on(air, rig.config, None) == path_on(air, rig.config, None) == ("WIDE1-1",), (
        "no path given: the radio's own, WIDE1-1 by default"
    )
    own = frozen_air(replace(spec, settings={**spec.settings, "path": "WIDE2-1"}))
    assert path_on(own, rig.config, None) == ("WIDE2-1",), "the path set on the radio"
    assert path_on(air, rig.config, ("OH2GBA-12",)) == ("OH2GBA-12",), (
        "the answers, the queries and QRU go through path_on, which takes the path given"
    )
    assert rig.prefs.path_for(STATION, None, HF_ID) == ("OH2GBA-12",), "what the book gives for HF is the way back"
    assert path_on(air, rig.config, ("OH2GBA-12", "RFONLY"), rf_only=True) == ("OH2GBA-12", "RFONLY")


async def test_an_answer_on_hf_to_a_station_heard_by_a_gateway_goes_back_by_the_gateway(rig: GatewayRig) -> None:
    rig.hear("OH2RCH-2*,OH2GBA-12*")
    asked = QueriesRig()
    asked.q = Queries(
        rig.radios, lambda: rig.config, asked.beacon, lambda radio=None: None, asked.book, rig.prefs.path_for, rig.clock
    )
    remember_stop(asked.q.stop)
    asked.q.on_packet(replace(asked.packet(STATION, Message("OH3XYZ", "?APRSP", None)), radio_id=HF_ID))
    await until(lambda: len(rig.hf.sent) == 1)
    assert rig.hf.sent[0].path_text == "OH2GBA-12,OH2RCH-2"


async def test_loras_own_paths_are_unchanged_for_a_station_heard_by_a_gateway(rig: GatewayRig) -> None:
    lora = StubTnc(max_frame=250, rtype=type_of("lora-tcp"), id=LORA_ID)
    rig.config = replace(rig.config, radios=(*rig.config.radios, RadioSpec(LORA_ID, "lora", "lora-tcp", "", True, 2)))
    rig.app.config = rig.config
    rig.radios.radios.append(LineAir(lora, lambda: rig.config, id=LORA_ID))
    rig.radios.on.add(LORA_ID)
    rig.radios.chosen[STATION] = LORA_ID
    rig.hear("OH2GBA-12*", radio=LORA_ID)
    assert rig.prefs.path_for(STATION, 1, LORA_ID) == ("WIDE1-1",)
    await rig.m.send(STATION, "Moi")
    assert [f.path_text for f in lora.sent] == ["WIDE1-1"] and rig.hf.sent == []


def test_a_radio_that_carries_paths_takes_path_ons_path_and_a_radio_that_carries_none_the_one_given() -> None:
    config = Config.from_data({})
    fm, hf = (frozen_air(config.radio(i)) for i in (FM_ID, HF_ID))  # type: ignore[arg-type]
    text = frozen_air(RadioSpec(LORA_ID, "fm", "tnc-text", "", True, 3))
    assert reply_path_on(fm, config, ("A",)) == reply_path_on(hf, config, ("A",)) == ("A",)
    assert reply_path_on(hf, config, None) == ("WIDE1-1",) and reply_path_on(fm, config, None) == tuple(
        config.beacon_path_calls
    )
    assert not text.allowed.paths and reply_path_on(text, config, ("A",)) == ("A",)
    assert reply_path_on(text, config, None) == ()


def test_the_app_reads_the_gateway_from_the_stations_latest_packet_on_the_radio() -> None:
    book = StationBook(lambda: T0)
    app = SimpleNamespace(
        stationbook=book, config=replace(Config.from_data({}), station_call="OH3XYZ", pairs=(PairSpec(1, 2, True),))
    )
    assert Services._gateway_path(app, "OH3ABC-9", HF_ID) == ()  # type: ignore[arg-type]
    info = b">status"
    book.take(
        Packet(
            T0,
            "in",
            b"",
            "OH3ABC-9",
            "APRS",
            ("OH2RCH-2*", "OH2GBA-12*"),
            info,
            parse(info, "OH3ABC-9", "APRS", T0),
            radio_id=HF_ID,
        )
    )
    assert (
        Services._gateway_path(app, "OH3ABC-9", HF_ID) == ("OH2GBA-12", "OH2RCH-2")
        and Services._gateway_path(app, "OH3ABC-9", FM_ID) == ()
    )  # type: ignore[arg-type]
    assert pairsetting.own_calls("OH3XYZ") == ("OH3XYZ",)


# The packet of OH2DPN as the pair OH2GBA-15 passed it to Mercury (the owner's log, 29 Nov 2026).
CAME = "OH2RDK-7,OH2RCH-2,OH2GBA-15*,RFONLY"
BACK = "OH2GBA-15,OH2RCH-2,OH2RDK-7"


async def test_a_message_and_an_ack_to_a_station_behind_a_pair_go_back_by_the_digipeaters_it_came_by(
    rig: GatewayRig,
) -> None:
    rig.hear(CAME)
    rig.m.on_packet(
        replace(rig.heard(STATION, "OH3XYZ", "TEST, TEST!!!", "BX"), path=tuple(CAME.split(",")), radio_id=HF_ID)
    )
    assert [f.path_text for f in rig.hf.sent] == [f"{BACK},RFONLY"], "the ack of a message that came RF only"
    assert await sent_path(rig, "ACK :)") == BACK


async def test_the_text_room_by_the_way_back_is_what_the_gateway_and_one_wide_hop_leave(rig: GatewayRig) -> None:
    rig.hear(CAME)
    assert rig.m.text_max(STATION) is None, "the longest text fits by the gateway and WIDE2-1"
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    assert rig.m.text_max(STATION) == 66


@pytest.mark.parametrize(
    ("rf_only", "length", "path"),
    [
        (False, 66, BACK),
        (False, 67, "OH2GBA-15,WIDE2-1"),
        (True, 59, f"{BACK},RFONLY"),
        (True, 60, "OH2GBA-15,WIDE2-1,RFONLY"),
        (True, 66, "OH2GBA-15,WIDE2-1,RFONLY"),
    ],
)
async def test_a_message_with_no_room_on_the_way_back_goes_whole_by_the_gateway_and_one_wide_hop(
    rig: GatewayRig, rf_only: bool, length: int, path: str
) -> None:
    await rig.prefs.set_rf_only(STATION, rf_only, HF_ID)
    rig.hear(CAME)
    assert await sent_path(rig, "y" * length) == path
    assert rig.hf.sent[-1].info.startswith(f":{STATION:<9}:{'y' * length}{{".encode()), "the whole text, never cut"


# ---- a path the operator set for the station on HF


async def test_a_message_and_its_ack_to_a_station_on_hf_with_a_path_set_there_go_by_exactly_that_path(
    rig: GatewayRig,
) -> None:
    rig.hear(CAME)
    await rig.prefs.set_path(STATION, "OH2GBA-15,OH2RCH-3,WIDE2-1", HF_ID)
    rig.m.on_packet(replace(rig.heard(STATION, "OH3XYZ", "Moi!", "12"), path=tuple(CAME.split(",")), radio_id=HF_ID))
    assert [f.path_text for f in rig.hf.sent] == ["OH2GBA-15,OH2RCH-3,WIDE2-1,RFONLY"]
    assert await sent_path(rig, "ACK :)") == "OH2GBA-15,OH2RCH-3,WIDE2-1"


async def test_a_direct_path_set_on_hf_sends_without_one_and_a_cleared_path_gives_the_way_back_again(
    rig: GatewayRig,
) -> None:
    rig.hear(CAME)
    await rig.prefs.set_path(STATION, "DIRECT", HF_ID)
    assert rig.prefs.path_for(STATION, 1, HF_ID) == ()
    await rig.prefs.set_path(STATION, "", HF_ID)
    assert rig.prefs.path_for(STATION, 1, HF_ID) == tuple(BACK.split(","))
    assert await sent_path(rig) == BACK


async def test_a_path_set_on_hf_counts_in_the_text_room_and_never_falls_back(rig: GatewayRig) -> None:
    rig.hear(CAME)
    await rig.prefs.set_path(STATION, BACK, HF_ID)
    assert rig.m.text_max(STATION) == 66 and rig.prefs.short_path(STATION, HF_ID) is None
    with pytest.raises(MessagingError) as refused:
        await rig.m.send(STATION, "x" * 67)
    assert refused.value.code == "message.too_long_for_radio"
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    assert rig.m.text_max(STATION) == 59
    assert rig.prefs.path_for(STATION, 1, HF_ID) == (*BACK.split(","), "RFONLY")


async def test_the_text_room_without_a_path_is_what_the_page_takes_seven_bytes_a_hop_from(rig: GatewayRig) -> None:
    rig.hear(CAME)
    room = rig.m.text_room(STATION)
    assert room == 87 and rig.m.text_room("OH2FM") is None, "a radio with no frame limit"
    await rig.prefs.set_path(STATION, BACK, HF_ID)
    assert rig.m.text_max(STATION) == room - 3 * 7 == 66
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    assert rig.m.text_room(STATION) == room and rig.m.text_max(STATION) == room - 4 * 7


# ---- an answer to a query of a Radio only station on HF


def answers_of(rig: GatewayRig) -> Answers:
    return Answers(rig.radios, lambda: rig.config, rig.prefs.path_for, short=rig.prefs.short_path)


def status_frame(rig: GatewayRig, length: int) -> ax25.Frame:
    return our_frame(rig.config, (), b">" + b"s" * (length - 1))


@pytest.mark.parametrize(
    ("length", "path", "sent"),
    [
        (79, f"{BACK},RFONLY", 79),
        (80, "OH2GBA-15,WIDE2-1,RFONLY", 80),
        (86, "OH2GBA-15,WIDE2-1,RFONLY", 86),
        (87, "OH2GBA-15,WIDE2-1,RFONLY", 86),
    ],
)
async def test_an_answer_with_no_room_on_the_way_back_goes_by_the_gateway_and_one_wide_hop_and_is_cut_only_then(
    rig: GatewayRig, length: int, path: str, sent: int
) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear(CAME)
    assert answers_of(rig).send(STATION, [status_frame(rig, length)], radio=rig.radios.get(HF_ID))
    frame = rig.hf.sent[-1]
    assert (frame.path_text, len(frame.info)) == (path, sent) and len(ax25.encode(frame)) <= 123


@pytest.mark.parametrize(("length", "sent"), [(79, 79), (80, 79)])
async def test_an_answer_by_a_path_set_on_hf_never_falls_back_and_is_cut_to_fit(
    rig: GatewayRig, length: int, sent: int
) -> None:
    await rig.prefs.set_rf_only(STATION, True, HF_ID)
    rig.hear(CAME)
    await rig.prefs.set_path(STATION, BACK, HF_ID)
    assert answers_of(rig).send(STATION, [status_frame(rig, length)], radio=rig.radios.get(HF_ID))
    frame = rig.hf.sent[-1]
    assert (frame.path_text, len(frame.info)) == (f"{BACK},RFONLY", sent)


async def test_the_app_gives_the_answers_the_shorter_path_of_the_book() -> None:
    import inspect

    from neoaprs import app

    source = inspect.getsource(app.Services._make_messaging)
    assert source.count("short=self.prefbook.short_path") == 3, "Qru, Messaging and Queries"
