"""The ack given again (neoaprs/services/passrows.py, passback.py): once the ack of a passed message has
gone back, a further copy of the message heard on the radio it first came in on is not passed again; the
gateway sends that same ack frame there again, paced as a pass on that radio, in no station's share."""

from neoaprs.coded import Reason
from neoaprs.policy import DIGI_DUPLICATE_SEC
from neoaprs.radiotype import FM_ID, HF_ID
from neoaprs.services.passback import PASS_BACK_SEC
from neoaprs.tnc2line import frame_of
from tests.test_pass_rows import pair_rig

KEYED = Reason("the radio is transmitting", "radio.transmitting")

# OH2GAX-2 on Packet two digipeaters from the gateway OH2GBA, HG7WHD on Mercury.
TO_HF = b"OH2GAX-2>APZNEO,OH2RDG,OH2RCH-2*,OH2GBA::HG7WHD   :Hello David{CT}"
ACK_ON_HF = b"HG7WHD>APZNEO,OH2GBA,WIDE2-1::OH2GAX-2 :ackCT}"
TO_FM = b"HG7WHD>APZNEO,OH2GBA,WIDE2-1::OH2GAX-2 :Hi, I am David{24}CT"
ACK_ON_FM = b"OH2GAX-2>APZNEO,OH2RDG*,OH2RCH-2*::HG7WHD   :ack24}CT"
AGAIN = DIGI_DUPLICATE_SEC + 1


def test_packet_to_mercury_a_retry_after_the_ack_went_back_gets_the_same_ack_on_packet_and_nothing_on_mercury() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_HF))
    rig.clock.advance(20)
    rig.hear(frame_of(ACK_ON_HF), radio_id=HF_ID)
    assert len(rig.hf.sent) == 1 and len(rig.tnc.sent) == 1
    first = rig.tnc.raw[0]
    for _ in range(2):
        rig.clock.advance(AGAIN)
        rig.hear(frame_of(TO_HF))
    assert len(rig.hf.sent) == 1, "the retries are not passed onto Mercury"
    assert rig.tnc.raw == [first] * 3, "the ack frame that went back, byte for byte, each time"
    assert rig.stats.passed[HF_ID].sent == 3 and rig.hf.stats.passed[FM_ID].sent == 1


def test_mercury_to_packet_a_retry_after_the_ack_went_back_gets_the_same_ack_on_mercury_in_no_share() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_FM), radio_id=HF_ID)
    rig.clock.advance(20)
    rig.hear(frame_of(ACK_ON_FM))
    assert len(rig.tnc.sent) == 1 and rig.hf.lines() == ["OH2GAX-2>APZNEO,OH2RDG,OH2RCH-2,OH2GBA*::HG7WHD   :ack24}CT"]
    for _ in range(2):
        rig.clock.advance(AGAIN)
        rig.hear(frame_of(TO_FM), radio_id=HF_ID)
    assert len(rig.tnc.sent) == 1, "the retries are not passed onto Packet"
    assert len(rig.hf.raw) == 3 and len(set(rig.hf.raw)) == 1, (
        "three acks of one station in five minutes on Mercury: those given again use no share of it"
    )


def test_an_ack_given_again_on_mercury_waits_while_the_radio_is_keyed_and_goes_when_it_is_free() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_FM), radio_id=HF_ID)
    rig.clock.advance(20)
    rig.hear(frame_of(ACK_ON_FM))
    rig.clock.advance(AGAIN)
    rig.hf.held = KEYED
    rig.hear(frame_of(TO_FM), radio_id=HF_ID)
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 1
    rig.hf.held = ""
    rig.clock.advance(5)
    rig.digi.passer.tick()
    assert len(rig.hf.sent) == 2 and rig.tnc.sent[1:] == []


def test_a_copy_before_the_ack_went_back_is_passed_and_one_after_ten_minutes_too() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_HF))
    rig.clock.advance(AGAIN)
    rig.hear(frame_of(TO_HF))
    assert len(rig.hf.sent) == 2, "no ack yet: the retry crosses"
    rig.hear(frame_of(ACK_ON_HF), radio_id=HF_ID)
    rig.clock.advance(PASS_BACK_SEC)
    rig.hear(frame_of(TO_HF))
    assert len(rig.hf.sent) == 3 and len(rig.tnc.sent) == 1


def test_a_copy_heard_on_the_other_radio_or_another_message_gets_no_ack_again() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_HF))
    rig.clock.advance(20)
    rig.hear(frame_of(ACK_ON_HF), radio_id=HF_ID)
    rig.clock.advance(AGAIN)
    rig.hear(frame_of(TO_HF.replace(b"{CT}", b"{CU}")))
    assert len(rig.hf.sent) == 2 and len(rig.tnc.sent) == 1, "another id is another message"
    rig.hear(frame_of(TO_HF.replace(b"OH2GBA", b"WIDE2-1")))
    assert len(rig.tnc.sent) == 1, "a copy that does not ask for the gateway is no request"


def test_another_message_with_the_id_of_one_acked_crosses_and_is_not_answered_with_the_old_ack() -> None:
    rig = pair_rig()
    rig.hear(frame_of(TO_HF))
    rig.clock.advance(20)
    rig.hear(frame_of(ACK_ON_HF), radio_id=HF_ID)
    rig.clock.advance(AGAIN)
    rig.hear(frame_of(b"OH2GAX-2>APZNEO,OH2RDG,OH2RCH-2*,OH2GBA::HG7WHD   :A different message{CT}"))
    assert len(rig.tnc.sent) == 1, "no ack goes back for a message that has not crossed"
    assert len(rig.hf.sent) == 2 and rig.hf.lines()[-1].endswith(":A different message{CT}")
