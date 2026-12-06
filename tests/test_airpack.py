"""Packed frames on the Mercury radio (neoaprs/airpack.py): every valid packet comes back byte for byte, a
text never grows, a message of 67 characters always fits with eight digipeaters, the cut drops the oldest
used calls, and the built-in table is what scripts/pack-table makes of the samples."""

import importlib.machinery
import importlib.util
import json
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from neoaprs import TOCALL, airpack, ax25
from neoaprs.airpack import Fit, Packed, PackError, fit, pack, unpack
from neoaprs.aprsmessage import FORBIDDEN, MAX_TEXT, format_ack, format_message
from neoaprs.configstatus import MAX_STATUS
from neoaprs.radiotype import HF_MAX_FRAME

ROOT = Path(__file__).resolve().parent.parent
CALL_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
ODD_CHARS = "".join(chr(c) for c in range(0x21, 0x7F) if chr(c) not in ",>:*-")
calls = st.one_of(
    st.text(alphabet=CALL_CHARS, min_size=1, max_size=6), st.text(alphabet=ODD_CHARS, min_size=1, max_size=6)
)
ssids = st.integers(0, 15)
addresses = st.builds(ax25.Address, calls, ssids)
digipeaters = st.builds(ax25.Address, calls, ssids, st.booleans())
destinations = st.one_of(st.just(ax25.Address(TOCALL)), addresses)
texts = st.one_of(
    st.binary(max_size=120),
    st.text(max_size=80).map(lambda t: t.encode("utf-8")),
    st.text(alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E), max_size=100).map(str.encode),
    st.just(b""),
)
ids = st.text(alphabet=CALL_CHARS + "abcxyz", min_size=1, max_size=5)


@st.composite
def message_infos(draw: st.DrawFn) -> bytes:
    to = draw(st.one_of(st.builds(str, addresses), st.text(alphabet=ODD_CHARS + " ", max_size=9)))
    text = draw(texts)
    tail = draw(
        st.one_of(
            st.just(b""),
            ids.map(lambda i: b"{" + i.encode()),
            st.tuples(ids, st.one_of(st.just(""), ids)).map(lambda p: f"{{{p[0]}}}{p[1]}".encode()),
        )
    )
    return b":" + to.ljust(9)[:9].encode("ascii") + b":" + text + tail


@st.composite
def frames(draw: st.DrawFn) -> ax25.Frame:
    control = draw(st.one_of(st.just(ax25.UI_CONTROL), st.just(0x13), st.integers(0, 255)))
    is_ui = control & ax25.UI_MASK == ax25.UI_CONTROL
    pid = draw(st.one_of(st.just(ax25.PID_NO_LAYER3), st.integers(0, 255))) if is_ui else ax25.PID_NO_LAYER3
    info = draw(st.one_of(texts, message_infos()))
    return ax25.Frame(
        draw(destinations),
        draw(addresses),
        tuple(draw(st.lists(digipeaters, max_size=ax25.MAX_PATH))),
        control,
        pid,
        info[: ax25.MAX_INFO],
    )


def round_trip(packets: list[Packed]) -> list[Packed]:
    data = pack(packets)
    assert data[0] & airpack.MARK and data[0] < 0x40
    return unpack(data)


@settings(max_examples=250)
@given(frames(), st.booleans())
def test_every_valid_packet_comes_back_byte_for_byte(frame: ax25.Frame, cut: bool) -> None:
    [back] = round_trip([Packed(frame, cut)])
    assert ax25.encode(back.frame) == ax25.encode(frame)
    assert back.cut == cut


@given(st.lists(st.tuples(frames(), st.booleans()), min_size=2, max_size=airpack.MAX_PACKETS))
def test_two_or_more_in_one_frame_come_back_in_order(items: list[tuple[ax25.Frame, bool]]) -> None:
    packets = [Packed(f, c) for f, c in items]
    try:
        back = round_trip(packets)
    except PackError:
        assert any(len(airpack.pack_packet(p.frame, p.cut)) > airpack.MAX_PACKED for p in packets)
        return
    assert [(ax25.encode(p.frame), p.cut) for p in back] == [(ax25.encode(p.frame), p.cut) for p in packets]


def test_a_frame_with_eight_digipeaters_non_ascii_and_an_empty_text_comes_back() -> None:
    path = (*hops("OH2RDP*,WIDE2*,OH2RCH-2,WIDE3-3,A,B-15,Z"), ax25.Address("c/1"))
    for info in (b"", b":OH2GBA   :", "Hyvää päivää, тест, 日本".encode(), bytes(range(256))[:200]):
        frame = ax25.Frame(ax25.Address("APDR15"), ax25.Address("OH2GBA", 7), path, info=info)
        [back] = round_trip([Packed(frame)])
        assert ax25.encode(back.frame) == ax25.encode(frame)


@given(st.binary(max_size=200))
def test_any_bytes_unpack_to_packets_or_raise_pack_error(data: bytes) -> None:
    try:
        packets = unpack(bytes([data[0] | 1]) + data[1:] if data else data)
    except PackError:
        return
    for one in packets:
        ax25.decode(one.raw)


@given(texts)
def test_a_text_never_grows(text: bytes) -> None:
    coding, coded = airpack._text(text)
    assert len(coded) <= len(text)
    assert airpack._read_text(coding, coded) == text


message_texts = st.text(
    alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E, exclude_characters=FORBIDDEN),
    min_size=MAX_TEXT,
    max_size=MAX_TEXT,
).filter(lambda t: not t.lower().startswith(("ack", "rej")))
own_path = st.lists(st.builds(ax25.Address, st.text(alphabet=CALL_CHARS, min_size=6, max_size=6), st.integers(10, 15)))


@settings(max_examples=300)
@given(
    message_texts,
    st.text(alphabet=ODD_CHARS, min_size=9, max_size=9),
    st.lists(
        st.builds(ax25.Address, st.text(alphabet=CALL_CHARS, min_size=6, max_size=6), st.integers(10, 15)),
        min_size=8,
        max_size=8,
    ),
)
def test_a_message_of_67_characters_always_fits_with_eight_digipeaters(
    text: str, to: str, path: list[ax25.Address]
) -> None:
    info = b":" + format_message(to, text, "ZZ", "ZZ")
    frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA", 15), tuple(path), info=info)
    raw = ax25.encode(frame)
    found = fit(raw, frame, HF_MAX_FRAME)
    assert found is not None and not found.packet.cut


@settings(max_examples=200)
@given(
    st.text(alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E), min_size=43, max_size=43),
    st.text(alphabet=st.characters(min_codepoint=0x20, max_codepoint=0x7E), min_size=MAX_STATUS, max_size=MAX_STATUS),
)
def test_every_comment_and_status_the_settings_take_fits_with_eight_digipeaters(comment: str, status: str) -> None:
    path = tuple(ax25.Address("OH2RDP", 15) for _ in range(ax25.MAX_PATH))
    for info in (
        b"=6010.20N/02456.40E-PHG2360" + comment.encode(),
        b";OBJECTNAM*061200z6010.20N/02456.40E-123/045" + comment.encode(),
        b">061200z" + status.encode(),
    ):
        frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA", 15), path, info=info)
        found = fit(ax25.encode(frame), frame, HF_MAX_FRAME)
        assert found is not None and not found.packet.cut, info


def hops(text: str) -> tuple[ax25.Address, ...]:
    return tuple(ax25.Address.parse(p) for p in text.split(","))


def test_a_frame_that_fits_plain_goes_as_it_is() -> None:
    frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA"), hops("WIDE1-1"), info=b">hello")
    raw = ax25.encode(frame)
    assert fit(raw, frame, HF_MAX_FRAME) == Fit(Packed(frame), False, len(raw), raw)
    assert airpack.air_bytes([Fit(Packed(frame), False, len(raw), raw)]) == raw


def test_the_cut_drops_the_oldest_used_calls_as_few_as_needed_and_marks_the_field_after_it() -> None:
    path = hops("OH2AAA-1*,OH2BBB-2*,OH2CCC-3*,OH2DDD-4*,WIDE2-1,OH2EEE,OH2FFF,OH2GGG")
    info = bytes(range(0x80, 0xC8))  # 72 bytes no coding shortens
    frame = ax25.Frame(ax25.Address("APDR15"), ax25.Address("OH2GBA", 9), path, info=info)
    raw = ax25.encode(frame)
    whole = airpack.packed_size([Packed(frame)])
    found = fit(raw, frame, whole - 5)
    assert found is not None and found.packet.cut
    assert found.packet.frame.path == path[1:], "one call dropped, the oldest used one"
    data = airpack.air_bytes([found])
    [back] = unpack(data)
    assert back.cut and back.frame.path == path[1:]
    assert pack([Packed(found.packet.frame, True)])[3 + 5 + 5 + 4] & 0x20, "cut-before-me on the field after the cut"
    assert fit(raw, frame, whole - 25) is None or fit(raw, frame, whole - 25).packet.frame.path[:1] == path[4:5]
    assert fit(raw, frame, whole - 30) is None, "never more than the used calls"


def test_with_nothing_after_the_cut_the_mark_is_on_from() -> None:
    frame = ax25.Frame(ax25.Address("APDR15"), ax25.Address("OH2GBA", 9), hops("OH2AAA*,WIDE2*"), info=bytes(110))
    raw = ax25.encode(frame)
    found = fit(raw, frame, airpack.packed_size([Packed(frame)]) - 10)
    assert found is not None and found.packet.frame.path == ()
    body = airpack.pack_packet(found.packet.frame, True)
    assert body[1 + 5 + 4] & 0x20 and body[1 + 5 + 4] & 0x40, "FROM carries cut-before-me and last"


def test_our_own_frame_is_never_cut() -> None:
    frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA"), hops("WIDE1-1,WIDE2-2"), info=bytes(200))
    assert fit(ax25.encode(frame), frame, HF_MAX_FRAME) is None


@pytest.mark.parametrize(
    "info",
    [
        b":" + format_message("OH2XYZ-9", "Arriving at six", "A7"),
        b":" + format_message("OH2XYZ-9", "Arriving at six", "A7", ""),
        b":" + format_message("OH2XYZ-9", "Arriving at six", "A7", "B3"),
        b":" + format_ack("EMAIL-2", "12345"),
        b":BLN1     :Club meeting",
    ],
)
def test_a_message_has_its_addressee_and_number_packed(info: bytes) -> None:
    frame = ax25.Frame(ax25.Address(TOCALL), ax25.Address("OH2GBA", 7), (), info=info)
    body = airpack.pack_packet(frame)
    assert (body[0] >> 2) & 3 != 0, "a message kind"
    [back] = unpack(pack([Packed(frame)]))
    assert back.frame.info == info


def test_the_built_in_table_is_what_the_script_makes_of_the_samples() -> None:
    loader = importlib.machinery.SourceFileLoader("pack_table", str(ROOT / "scripts" / "pack-table"))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec is not None
    script = importlib.util.module_from_spec(spec)
    loader.exec_module(script)
    made = script.rendered(script.build((ROOT / "scripts" / "packtable-samples.txt").read_text(encoding="utf-8")))
    assert (ROOT / "neoaprs" / "packtable.json").read_text(encoding="utf-8") == made
    assert json.loads(made)["version"] == airpack.VERSION
