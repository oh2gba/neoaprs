"""The gateway's way back (neoaprs/services/passrows.py): a message, an ack or a rej passed onto a radio
that carries a path to a station whose packet the gateway passed the other way lately goes on by the
digipeaters that packet came by, in reverse; every copy of it goes the way its first copy went."""

import logging
import pytest

from neoaprs.pairsetting import PairSpec
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.passback import PASS_BACK_SEC
from neoaprs.tnc2line import frame_of
from tests.test_digipeater import Rig
from tests.test_pass_rows import THREE, own_rig

# OH2DPN on Packet two digipeaters from the gateway OH2GBA, HG7WHD on Mercury.
MESSAGE = b"OH2DPN>APZNEO,OH2RDK-7,OH2RCH-2*,OH2GBA,RFONLY::HG7WHD   :TEST, TEST!!!{BX}"
ACK = b"HG7WHD>APZNEO,OH2GBA,RFONLY::OH2DPN   :ackBX}"
REPLY = b"HG7WHD>APZNEO,OH2GBA::OH2DPN   :ACK :){08}BX"


def pair_rig() -> Rig:
    rig = Rig()
    rig.set(digi_enabled=False, pairs=(PairSpec(FM_ID, HF_ID, True),))
    return rig


def crossed(rig: Rig) -> None:
    rig.hear(frame_of(MESSAGE))
    assert rig.hf.lines() == ["OH2DPN>APZNEO,OH2RDK-7,OH2RCH-2,OH2GBA*,RFONLY::HG7WHD   :TEST, TEST!!!{BX}"]
    rig.clock.advance(26)


def test_the_ack_and_the_reply_from_mercury_go_on_by_the_digipeaters_the_message_came_by(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.digipeater")
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(ACK), radio_id=HF_ID)
    rig.clock.advance(4)
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    assert rig.tnc.lines() == [
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7,RFONLY::OH2DPN   :ackBX}",
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){08}BX",
    ]
    assert [r.getMessage() for r in caplog.records][-1] == (
        "passed HG7WHD>APZNEO by the gateway OH2GBA from Mercury to Packet: the path OH2GBA is sent as OH2GBA*,OH2RCH-2,OH2RDK-7"
    )


@pytest.mark.parametrize(
    ("path", "sent"),
    [
        ("OH2GBA", "OH2GBA*,OH2RCH-2,OH2RDK-7"),
        ("OH2GBA,WIDE1-1,WIDE2-2", "OH2GBA*,WIDE1-1,WIDE2-2"),
        ("OH2GBA,NOGATE", "OH2GBA*,OH2RCH-2,OH2RDK-7,NOGATE"),
        ("OH2GBA,OH2RCH-3", "OH2GBA*,OH2RCH-3"),
        ("OH2GBA,OH2RCH-2,OH2RDK-7", "OH2GBA*,OH2RCH-2,OH2RDK-7"),
        ("OH2GBA,WIDE2-1,OH2RCH-3", "OH2GBA*,WIDE2-1,OH2RCH-3"),
        ("OH2GBA,WIDE2-1,RFONLY", "OH2GBA*,OH2RCH-2,OH2RDK-7,RFONLY"),
    ],
    ids=[
        "nothing-after",
        "aliases-kept",
        "marker-kept",
        "a-call-named",
        "the-way-named",
        "an-alias-and-a-call",
        "the-reply-path-before-0.40",
    ],
)
def test_the_way_back_is_put_in_only_where_nothing_but_a_marker_follows_the_gateway(path: str, sent: str) -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(f"HG7WHD>APZNEO,{path}::OH2DPN   :ackBX}}".encode()), radio_id=HF_ID)
    assert rig.tnc.lines() == [f"HG7WHD>APZNEO,{sent}::OH2DPN   :ackBX}}"]


def test_ten_minutes_after_the_crossing_nothing_is_replaced_and_just_before_it_is() -> None:
    rig = pair_rig()
    crossed(rig)
    rig.clock.advance(PASS_BACK_SEC - 26 - 1)
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    rig.clock.advance(1)
    rig.hear(frame_of(REPLY.replace(b"{08}", b"{09}")), radio_id=HF_ID)
    assert [line.split(":")[0] for line in rig.tnc.lines()] == [
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7",
        "HG7WHD>APZNEO,OH2GBA*",
    ]


def test_to_a_station_whose_packet_never_crossed_nothing_is_replaced() -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(b"HG7WHD>APZNEO,OH2GBA::OH2ABC-9 :Moi{11"), radio_id=HF_ID)
    rig.hear(frame_of(b"OH2DPN>APZNEO,OH2RCH-2*,OH2GBA::OH2ABC-9 :Moi{12"))
    assert rig.tnc.lines() == ["HG7WHD>APZNEO,OH2GBA*::OH2ABC-9 :Moi{11"]
    assert rig.hf.lines()[-1] == "OH2DPN>APZNEO,OH2RCH-2,OH2GBA*::OH2ABC-9 :Moi{12", (
        "onto the radio that carries no path nothing is replaced"
    )


def test_a_packet_that_is_no_message_keeps_its_path() -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(b"HG7WHD>APZNEO,OH2GBA:>status"), radio_id=HF_ID)
    assert rig.tnc.lines() == ["HG7WHD>APZNEO,OH2GBA*:>status"]


def test_two_stations_that_crossed_by_different_digipeaters_each_get_their_own_way_back() -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(b"OH3ABC-9>APRS,OH2RCH-3*,OH2GBA::HG7WHD   :Hei{7"))
    rig.hear(frame_of(b"HG7WHD>APZNEO,OH2GBA::OH3ABC-9 :ack7"), radio_id=HF_ID)
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    assert rig.tnc.lines() == [
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-3::OH3ABC-9 :ack7",
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){08}BX",
    ]


@pytest.mark.parametrize(
    ("came", "sent"),
    [
        ("WIDE1*,OH2RCH-2*", "OH2GBA*,OH2RCH-2,WIDE2-1"),
        ("", "OH2GBA*"),
    ],
    ids=["an-alias-on-the-way", "heard-direct"],
)
def test_a_way_with_a_hop_that_names_no_digipeater_ends_in_one_wide_hop(came: str, sent: str) -> None:
    rig = pair_rig()
    rig.hear(frame_of(f"OH2DPN>APZNEO,{came + ',' if came else ''}OH2GBA::HG7WHD   :Hei{{3".encode()))
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    assert rig.tnc.lines() == [f"HG7WHD>APZNEO,{sent}::OH2DPN   :ACK :){{08}}BX"]


def test_a_way_back_that_would_make_the_path_longer_than_ax25_allows_is_not_put_in() -> None:
    rig = pair_rig()
    came = ",".join(f"OH2RC{n}-2" for n in range(7))
    rig.hear(frame_of(f"OH2DPN>APZNEO,{came}*,OH2GBA::HG7WHD   :Hei{{3".encode()))
    rig.hear(frame_of(b"HG7WHD>APZNEO,OH2GBA,NOGATE::OH2DPN   :ack3"), radio_id=HF_ID)
    assert rig.tnc.lines() == ["HG7WHD>APZNEO,OH2GBA*,NOGATE::OH2DPN   :ack3"]


def test_an_ack_with_no_path_that_goes_back_by_the_passed_message_takes_the_way_back_too() -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(b"HG7WHD>APZNEO::OH2DPN   :ackBX"), radio_id=HF_ID)
    assert rig.tnc.lines() == ["HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ackBX"]


# A stranger's frame with OH2DPN's call and made-up used hops: its way back leads nowhere.
FORGED = b"OH2DPN>APRS,OH2ZZZ-1*,OH2ZZY-2*,OH2GBA:>x"


@pytest.mark.parametrize(
    ("frame", "retraced", "written"),
    [
        (REPLY, "OH2GBA*,OH2ZZY-2,OH2ZZZ-1::OH2DPN   :ACK :){08}BX", "OH2GBA*::OH2DPN   :ACK :){08}BX"),
        (ACK, "OH2GBA*,OH2ZZY-2,OH2ZZZ-1,RFONLY::OH2DPN   :ackBX}", "OH2GBA*,RFONLY::OH2DPN   :ackBX}"),
    ],
    ids=["message", "ack"],
)
def test_every_copy_goes_the_way_the_first_went_even_when_the_way_changed_since(
    frame: bytes, retraced: str, written: str
) -> None:
    rig = pair_rig()
    crossed(rig)
    rig.hear(frame_of(FORGED))
    for _ in range(3):
        rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
        rig.hear(frame_of(frame), radio_id=HF_ID)
    rig.hear(frame_of(MESSAGE.replace(b"OH2RDK-7,OH2RCH-2*", b"OH2RCH-3*")))
    rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
    rig.hear(frame_of(frame), radio_id=HF_ID)
    assert [line.split(">", 1)[1] for line in rig.tnc.lines()] == [f"APZNEO,{retraced}"] * 4


def test_another_message_of_the_station_starts_by_the_way_back() -> None:
    rig = pair_rig()
    crossed(rig)
    for frame in (REPLY, REPLY.replace(b"{08}", b"{09}"), REPLY):
        rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
        rig.hear(frame_of(frame), radio_id=HF_ID)
    assert rig.tnc.lines() == [
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){08}BX",
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){09}BX",
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :ACK :){08}BX",
    ]


def test_a_copy_within_the_duplicate_time_is_not_passed_and_does_not_count_as_a_try() -> None:
    rig = pair_rig()
    crossed(rig)
    for wait in (0, DIGI_DUPLICATE_SEC - 1, DIGI_DUPLICATE_SEC + 1):
        rig.clock.advance(wait)
        rig.hear(frame_of(REPLY), radio_id=HF_ID)
    assert [line.split(":")[0] for line in rig.tnc.lines()] == ["HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7"] * 2


def test_an_ack_and_a_message_with_the_same_id_each_take_the_way_back_first() -> None:
    rig = pair_rig()
    crossed(rig)
    for frame in (ACK, b"HG7WHD>APZNEO,OH2GBA::OH2DPN   :Moi{BX"):
        rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
        rig.hear(frame_of(frame), radio_id=HF_ID)
    assert rig.tnc.lines() == [
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7,RFONLY::OH2DPN   :ackBX}",
        "HG7WHD>APZNEO,OH2GBA*,OH2RCH-2,OH2RDK-7::OH2DPN   :Moi{BX",
    ]


def test_between_two_radios_that_both_carry_paths_the_way_back_is_put_in_too() -> None:
    rig = own_rig(THREE, PairSpec(FM_ID, 3, True))
    rig.hear(frame_of(b"OH2DPN>APZNEO,OH2RCH-2*,OH2GBA::HG7WHD   :Hei{3"))
    rig.hear(frame_of(b"HG7WHD>APZNEO,OH2GBA::OH2DPN   :ack3"), radio_id=3)
    assert rig.tnc.lines() == ["HG7WHD>APZNEO,OH2GBA*,OH2RCH-2::OH2DPN   :ack3"]


def test_a_copy_goes_the_way_its_first_copy_went_also_when_the_first_had_no_way_back_to_take() -> None:
    rig = pair_rig()
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    rig.clock.advance(26)
    crossed(rig)
    rig.clock.advance(DIGI_DUPLICATE_SEC + 1)
    rig.hear(frame_of(REPLY), radio_id=HF_ID)
    assert [line.split(">", 1)[1] for line in rig.tnc.lines()] == ["APZNEO,OH2GBA*::OH2DPN   :ACK :){08}BX"] * 2
