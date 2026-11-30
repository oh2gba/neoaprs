"""Damaged frames (neoaprs/framedamage.py): what counts as one, from the bytes an AnyTone D890UV sent over
Bluetooth (zeros in place of a frame's later bytes, frames cut at 11 bytes, a frame without its first
bytes), and what a whole frame is."""

import pytest

from neoaprs import ax25, kiss
from neoaprs.framedamage import START_MISSING, damage


def kiss_frame(text: str, zeros: int = 0) -> kiss.KissFrame:
    """The KISS frame of a captured hex text (its command byte first) and `zeros` zero bytes after it."""
    data = bytes.fromhex(text) + bytes(zeros)
    return kiss.KissFrame(port=data[0] >> 4, command=data[0] & 0x0F, payload=data[1:])


WEATHER = (
    "0082a0a4a64040e0968a6490ac92fa96886486928ce2ae92888a6240e103f021343033382e35384e2f30373432362e3136575f303937"
    "2f30303167303032743034397230303670303234503032346839396230393937362045636f77697474205753393020576561746865722053746174696f6e"
)
TELEMETRY = "0082a09a92606c609686649a889c64ae92888a64406503f054233033312c3139332c3036382c3031372c3036342c3030302c3030303030303030"
DIGI = (
    "0082a088ae6270e0ae62949a8240f4ae8464b49292fe9686649a889ce4ae92888a6440e103f021343131382e35364e5330373332372e3536"
    "5723504847373234304150525320494741544520616e64204449474920"
)
POSITION_THEN_ZEROS = "0082a0a8ae6268609c64b0a0404066968464968886e296886486928ce2ae92888a6440e103f021343035312e38304e"
ZEROS_IN_THE_MIDDLE = (
    "0082a09a92606c6096886486928c629686648e9eaee49686649a889ce4ae92888a6440e103f0403330303935337a343033372e3231"
    "4e2f30373430352e3432577269476174652047720000000000000000000000000000000000000000000000000000000000000000000074207b55495633324e7d0d"
)
CALL_THEN_ZEROS = "0082a0a8ae6268609c"
CUT = "0082a09c66706660ae82648e"
START_LOST = (
    "96a640609686649a889ce4ae92888a64406303f0403330303935337a343130302e35314e2f30373333392e3136575f3138362f3030316730"
    "3031743035327230303470303233503032336838396231303035"
)


@pytest.mark.parametrize("text", [WEATHER, TELEMETRY, DIGI])
def test_the_whole_frames_of_the_capture_are_whole(text: str) -> None:
    assert damage(kiss_frame(text)) == ""


@pytest.mark.parametrize(
    "frame,said",
    [
        (kiss_frame(POSITION_THEN_ZEROS, 40), "zeros from byte 47 of 86"),
        (kiss_frame(ZEROS_IN_THE_MIDDLE), "zeros from byte 73 of 117"),
        (kiss_frame(CALL_THEN_ZEROS, 80), "zeros from byte 9 of 88"),
        (kiss_frame(CUT), "cut short after 11 bytes"),
        (kiss_frame(START_LOST, 46), START_MISSING),
    ],
)
def test_the_damaged_frames_of_the_capture_say_how(frame: kiss.KissFrame, said: str) -> None:
    assert damage(frame) == said


def frame_bytes(info: bytes = b">hello", path: tuple[str, ...] = ("WIDE1-1",), control: int = 0x03) -> bytes:
    return ax25.encode(
        ax25.Frame(ax25.Address("APRS"), ax25.Address("OH2GBA", 7), tuple(ax25.Address.parse(p) for p in path), control)
    ) + (info if control == 0x03 else b"")


def test_a_zero_in_the_information_field_is_damage_and_unreadable_aprs_is_not() -> None:
    assert damage(kiss.KissFrame(0, 0, frame_bytes(b">hel\x00lo"))) == "zeros from byte 28 of 30"
    assert damage(kiss.KissFrame(0, 0, frame_bytes(b"!not a position at all"))) == ""


def test_a_frame_that_stops_before_its_control_byte_or_pid_is_cut_short() -> None:
    whole = frame_bytes()
    assert damage(kiss.KissFrame(0, 0, whole[:21])) == "cut short after 21 bytes", "the address field and no control"
    assert damage(kiss.KissFrame(0, 0, whole[:22])) == "cut short after 22 bytes", "a UI control and no PID"
    assert damage(kiss.KissFrame(0, 0, whole[:23])) == "", "a UI frame with an empty information field"


def test_a_whole_frame_of_another_kind_is_no_damage() -> None:
    receive_ready = frame_bytes(path=(), control=0x01)
    assert len(receive_ready) == 15 and damage(kiss.KissFrame(0, 0, receive_ready)) == ""


def test_an_address_field_that_does_not_end_within_ten_addresses_is_damage() -> None:
    eleven = b"".join(bytes(b << 1 for b in b"WIDE  ") + b"\x60" for _ in range(11)) + b"\x03\xf0>"
    assert damage(kiss.KissFrame(0, 0, eleven)) == "its address field does not end"


def test_a_frame_whose_command_byte_is_no_data_frame_lost_its_start_and_any_data_port_is_kept() -> None:
    assert damage(kiss.KissFrame(0, 1, frame_bytes())) == START_MISSING
    assert damage(kiss.KissFrame(1, 0, frame_bytes())) == "", "a TNC with two radio ports sends port 1"


def test_a_zero_in_an_ssid_byte_is_no_damage() -> None:
    """An SSID byte of 0 is SSID 0 with the reserved bits clear, which a sloppy TNC sends."""
    data = bytearray(frame_bytes())
    data[13] = 0x00  # the source's SSID byte, not the last address
    assert damage(kiss.KissFrame(0, 0, bytes(data))) == ""
