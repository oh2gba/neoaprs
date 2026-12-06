"""Tests for the Dummy Mercury radio (neoaprs/dummyhfscene.py, dummyline.py, profile `dummy-hf`):
slow beacons from distant stations, packets marked `dummy`, no modem started, and cleanup when the
radio stops being a Dummy (Controller._leave_dummy)."""

import asyncio
import contextlib
import logging
import os
import sqlite3
import sys
import threading
import time
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from neoaprs import ax25, dummyline, kiss
from neoaprs.aprsmessage import parse_message
from neoaprs.clock import utc
from neoaprs.dummyhfscene import ACK_AFTER_SEC, FIRST_BEACONS_SEC, HELLO, STATIONS, HfScene
from neoaprs.dummyline import DUMMY_PATH
from neoaprs.geo import distance_km
from neoaprs.mercury import DELIVERY_SEC
from neoaprs.mercuryspeaker import BLOCK_BYTES, SILENCE, SpeakerAudio, player_command
from neoaprs.packet import Position
from neoaprs.mercurydriver import MercuryDriver
from neoaprs.radioregistry import driver_key
from neoaprs.radiospec import FM_ID, HF_ID
from neoaprs.radiotype import HF_BEACON_JITTER_SEC
from neoaprs.radiotypes import type_of
from neoaprs.source import Source
from neoaprs.tnc import Tnc
from neoaprs.tncmode import read_frame
from neoaprs.tncprofile import DUMMY_HF, HF_PROFILES, MERCURY, MERCURY_OWN, hf_profile_of
from tests.support import fakemercury
from tests.support.clock import FixedClock
from tests.support.env import Env, until, until_started
from tests.support.hfchannel import NONBLOCK
from tests.support.modemports import own_ports
from tests.support.mercuryworld import World
from tests.test_dummy import refuse_the_world

START = utc(2026, 11, 2, 12, 0, 0)
HELSINKI = (60.17, 24.94)
ME = "OH2GBA"


def play(scene: HfScene, seconds: int, step: int = 5) -> list[tuple[int, ax25.Frame]]:
    out: list[tuple[int, ax25.Frame]] = []
    for t in range(0, seconds + 1, step):
        out += [(t, f) for f in scene.due(START + timedelta(seconds=t))]
    return out


def test_the_profile_is_the_hf_radios_second_type_with_the_rules_of_hf_and_no_line() -> None:
    assert (
        HF_PROFILES == (MERCURY, MERCURY_OWN, DUMMY_HF)
        and hf_profile_of("dummy-hf") is DUMMY_HF
        and hf_profile_of(" mercury ") is MERCURY
    )
    assert (
        DUMMY_HF.transport == "dummy"
        and type_of(DUMMY_HF.key).kind == "hf"
        and type_of(DUMMY_HF.key).limits.max_frame == 123
        and not DUMMY_HF.can_probe
        and DUMMY_HF.baud is None
    )
    with pytest.raises(Exception, match="not a type of a Mercury radio") as refused:
        hf_profile_of("dummy")
    assert getattr(refused.value, "code", "") == "setting.not_hf_profile"


def test_the_stations_are_fixed_hundreds_of_kilometres_away_on_the_q_prefix_and_every_frame_is_direct_and_decodes() -> (
    None
):
    frames = play(HfScene(HELSINKI, START), 3 * 3600)
    assert frames, "something came"
    calls = {str(f.source) for _, f in frames}
    assert calls == {s.call for s in STATIONS} and all(c.startswith("Q") and 4 <= len(c) <= 6 for c in calls)
    for _, frame in frames:
        [kiss_frame] = kiss.KissDecoder().feed(kiss.encode(ax25.encode(frame)))
        read = read_frame(kiss_frame, START, True, radio_id=HF_ID)
        assert not isinstance(read, str), read
        packet = read[0]
        assert (
            packet.via == "dummy"
            and packet.radio_id == HF_ID
            and frame.path == ()
            and isinstance(packet.decoded, Position)
        )
        assert 140 < distance_km(*HELSINKI, packet.decoded.lat, packet.decoded.lon) < 1200
        assert packet.decoded.course_deg is None and packet.decoded.speed_kmh is None and packet.decoded.messaging, (
            "a fixed station that takes messages"
        )


def test_the_first_beacons_come_within_two_minutes_and_then_every_half_hour_to_an_hour_with_the_random_pause() -> None:
    scene = HfScene(HELSINKI, START)
    first = play(scene, 130, step=1)
    assert [t for t, _ in first] == [int(s) for s in FIRST_BEACONS_SEC] and len(
        {str(f.source) for _, f in first}
    ) == len(STATIONS)
    assert first[0][0] <= 10, "the map fills while the operator watches"
    later = play(HfScene(HELSINKI, START), 6 * 3600, step=1)
    for station in STATIONS:
        times = [t for t, f in later if str(f.source) == station.call]
        gaps = [b - a for a, b in zip(times, times[1:])]
        assert gaps and all(station.every_sec <= gap <= station.every_sec + HF_BEACON_JITTER_SEC + 1 for gap in gaps), (
            station.call,
            gaps,
        )
        assert 1800 <= station.every_sec <= 3600
    assert len({str(f.source) for _, f in later}) == len(STATIONS) and len(later) < 60, (
        "a Mercury channel is a quiet one"
    )


def from_us(info: bytes) -> ax25.Frame:
    return ax25.Frame(ax25.Address("APRS"), ax25.Address.parse(ME), (), info=info)


def test_the_nearest_station_acks_a_message_a_frame_each_way_later_and_answers_once_nothing_else_is_repeated() -> None:
    scene = HfScene(HELSINKI, START)
    # (the first beacons are out of the way)
    play(scene, 200)
    talker = next(s for s in STATIONS if s.answers)
    scene.react(from_us(b":" + talker.call.ljust(9).encode() + b":Hello{7"), START + timedelta(seconds=200))
    scene.react(from_us(b"=6010.00N/02456.00E-me"), START + timedelta(seconds=200))
    heard = [(t - 200, f) for t, f in play(scene, 260, step=1) if t > 200]
    acks = [(t, f) for t, f in heard if parse_message(f.info[1:]).ack_id == "7"]
    texts = [(t, f) for t, f in heard if parse_message(f.info[1:]).text == HELLO]
    assert (
        len(acks) == 1
        and len(texts) == 1
        and str(acks[0][1].source) == talker.call
        and str(texts[0][1].source) == talker.call
    )
    assert abs(acks[0][0] - ACK_AFTER_SEC) < 1 and ACK_AFTER_SEC == 2 * DELIVERY_SEC and texts[0][0] > acks[0][0], (
        "the ack a frame's time each way later, the text after it"
    )
    assert all(str(f.source) != ME for _, f in heard), "no digipeater on Mercury: nothing of ours comes back"
    # (a retry: acked again, not answered again)
    scene.react(from_us(b":" + talker.call.ljust(9).encode() + b":Hello{7"), START + timedelta(seconds=300))
    again = [f for t, f in play(scene, 400, step=1) if t > 300]
    assert [parse_message(f.info[1:]).ack_id for f in again] == ["7"]
    other = next(s for s in STATIONS if not s.answers)
    scene.react(from_us(b":" + other.call.ljust(9).encode() + b":Hello{8"), START + timedelta(seconds=400))
    assert [f for t, f in play(scene, 500, step=1) if t > 400] == [], (
        "the other stations take a message and stay quiet, as most do"
    )


@pytest.fixture
def fast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(dummyline, "TICK_SEC", 0.01)


@pytest.fixture(autouse=True)
def _ports_of_this_test(monkeypatch: pytest.MonkeyPatch) -> None:
    """The made-up Mercury that is the speaker asks for free ports from a base of this test's own
    (tests/support/modemports.py), not from Mercury's defaults, where a real Mercury of this machine
    may listen."""
    own_ports(monkeypatch)


class Spoken:
    def __init__(self) -> None:
        self.frames: list[bytes] = []

    def play(self, data: bytes) -> None:
        self.frames.append(data)


async def test_the_tnc_with_the_dummy_hf_profile_hears_the_stations_on_the_radio_hf_marked_dummy_plays_what_it_sends_and_opens_nothing(
    fast: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    tried = refuse_the_world(monkeypatch)
    clock = FixedClock(START)
    tnc = Tnc(profile=DUMMY_HF, port=DUMMY_PATH, clock=clock)
    spoken = Spoken()
    tnc.modem = spoken  # type: ignore[assignment]
    heard: list[tuple[str, str, str, str]] = []
    tnc.packet.connect(lambda p: heard.append((p.direction, p.source, p.via, p.radio_id)))
    await tnc.start()
    assert (
        tnc.state is Source.State.CONNECTED
        and tnc.usable
        and tnc.is_dummy
        and tnc.rtype.kind == "hf"
        and tnc.max_frame == 123
    )
    await until_started(lambda: tnc.confirmed)
    assert tnc.send_frame(from_us(b":Q3TKU    :Hello{5"))
    for _ in range(40):
        clock.advance(5)
        await asyncio.sleep(0.02)
    await tnc.stop()
    assert len(spoken.frames) == 1 and spoken.frames[0].startswith(b"\xc0"), (
        "what we sent went to the speaker as KISS bytes"
    )
    assert {s for d, s, _, _ in heard if d == "in"} >= {"Q3TKU", "Q5OUL"} and all(
        v == "dummy" and r == HF_ID for _, _, v, r in heard
    )
    assert any(d == "in" and s == "Q3TKU" for d, s, _, _ in heard) and tnc.stats.rejected == 0
    assert tried == [] and "dummy Mercury radio" in tnc.describe() and "nothing goes on the air" in tnc.describe()


async def test_the_daemon_with_the_dummy_hf_radio_has_distant_stations_heard_on_hf_starts_mercury_as_the_speaker_and_plays_the_beacon(
    tmp_path: Path, fast: None, caplog: pytest.LogCaptureFixture
) -> None:
    """Where there are named pipes (Linux, macOS) the bundled Mercury is started on its fifo backend
    as the speaker and the beacon goes to it; on Windows the speaker is not started (the modem on
    the default sound devices would be heard, and hear, for real) and the Dummy Mercury radio runs
    without the sound: the made-up stations are heard all the same."""
    caplog.set_level(logging.INFO, logger="neoaprs.mercury")
    e = Env(
        tmp_path,
        radio=False,
        settings={
            "fm/enabled": "false",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
            "station/lat": "60.17",
            "station/lon": "24.94",
            "beacon/interval_min": "30",
        },
    )
    # (the program that stands in for Mercury: it keeps what its KISS port is given)
    e.mercury._finder = fakemercury.program
    await e.start()
    await until_started(lambda: e.hf.state is Source.State.CONNECTED)
    assert e.hf.is_dummy and e.hf.rtype.kind == "hf" and e.hf.rtype.transport == "dummy" and not e.hf.rtype.can.tune, (
        "the Dummy Mercury radio: no Mercury of its own to tune"
    )
    radio = e.ctl.radios.get(HF_ID)
    assert (
        radio is not None
        and radio.rtype.dummy
        and radio.rtype.driver == "mercury"
        and driver_key(radio.spec) == radio.driver_key == "mercury"
        and isinstance(radio.driver, MercuryDriver)
    ), "the modem's driver runs it: the program is its speaker"
    assert (
        radio.line is e.hf
        and radio.driver.modem is e.mercury
        and e.ctl.radios.enabled() == [radio]
        and e.ctl.radios.senders() == [radio]
        and (radio.name, radio.max_frame) == ("Mercury", 123)
    )
    speaking = hasattr(os, "mkfifo")
    if speaking:
        assert (
            e.mercury.speaker
            and e.mercury.state in ("starting", "running")
            and e.mercury.keying.kind == "vox"
            and e.mercury.sound_card == ""
        )
        started = next(line for line in caplog.text.splitlines() if "Mercury started" in line)
        assert (
            (e.mercury.home / "mercury-capture.fifo").exists()
            and "-x fifo" in started
            and "-P none" in started
            and "-m 1" in started
        ), "Mercury runs on the fifo backend, paced by the daemon, where there are named pipes"
        await until_started(lambda: e.mercury.speaker_line.open)
    else:
        assert e.mercury.state == "stopped" and e.mercury.starts == 0 and "no named pipes" in caplog.text, (
            "on Windows the speaker is not started, and the log says why"
        )
    # (real seconds: a slow runner needs more than 40 steps of 20 ms to play the made-up day;
    # Windows CI heard 3 stations in that)
    deadline = asyncio.get_running_loop().time() + 20.0
    while asyncio.get_running_loop().time() < deadline:
        e.now.advance(5)  # type: ignore[attr-defined]
        await asyncio.sleep(0.05)
        # (the made-up stations; our own is in the book too, and counted it the wait ended one
        # station early)
        heard = [s for s in e.ctl.stationbook.stations() if s.call.startswith("Q")]
        if len(heard) >= 4 and (not speaking or e.mercury.speaker_line.played >= 1):
            break
    stations = [s for s in e.ctl.stationbook.stations() if s.call.startswith("Q")]
    assert len(stations) >= 4 and all(s.heard_on(HF_ID).count > 0 and s.heard_on(FM_ID).count == 0 for s in stations)
    if speaking:
        assert e.mercury.speaker_line.played >= 1, "the beacon went to the speaker"
        await until_started(
            lambda: (
                (e.mercury.home / fakemercury.BROADCAST_FILE).exists()
                and (e.mercury.home / fakemercury.BROADCAST_FILE).stat().st_size > 0
            )
        )
    assert e.ctl.config.serial_last_port == ""
    await e.stop()
    assert e.mercury.state == "stopped"


@pytest.mark.slow("runs a daemon with its radios and services through its loop")
async def test_in_the_hf_world_a_dummy_station_hears_the_made_up_stations_and_nothing_of_it_reaches_the_air(
    tmp_path: Path, fast: None
) -> None:
    w = World(tmp_path, frame_sec=0.2)
    a = await w.add("OH2A")
    b = await w.add("OH2B", lat=61.5, lon=23.8)
    d = Env(
        tmp_path / "OH2D",
        radio=False,
        settings={
            "station/call": "OH2D",
            "fm/enabled": "false",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
            "station/lat": "60.17",
            "station/lon": "24.94",
            "beacon/interval_min": "30",
            "messages/alert": "false",
        },
    )
    # (no program at all: the speaker is a nice-to-have, and the dummy works without it)
    d.mercury._finder = lambda: None
    await w.start()
    await d.start()
    await until_started(lambda: d.hf.state is Source.State.CONNECTED)
    assert d.mercury.state == "waiting" and d.hf.usable, (
        "no Mercury: nothing to hear, the Dummy Mercury radio runs all the same"
    )
    assert d.beacon_2.send_now("request")
    for _ in range(30):
        d.now.advance(5)  # type: ignore[attr-defined]
        await asyncio.sleep(0.02)
    assert any(s.call.startswith("Q") and s.heard_on(HF_ID).count > 0 for s in d.ctl.stationbook.stations())
    assert (
        w.air.delivered == []
        and not any(s.call == "OH2D" for s in a.ctl.stationbook.stations())
        and not any(s.call == "OH2D" for s in b.ctl.stationbook.stations())
    )
    await d.stop()


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes: POSIX")
def test_the_speakers_audio_paces_silence_into_mercurys_capture_pipe_and_hands_what_mercury_plays_to_the_player(
    tmp_path: Path,
) -> None:
    out = tmp_path / "heard.raw"
    audio = SpeakerAudio(
        tmp_path,
        player=lambda: [
            sys.executable,
            "-c",
            "import sys; open(sys.argv[1], 'wb').write(sys.stdin.buffer.read())",
            str(out),
        ],
    )
    assert audio.prepare() and audio.capture.exists() and audio.playback.exists()
    started = time.monotonic()
    audio.start()
    try:
        cap = os.open(audio.capture, os.O_RDONLY | NONBLOCK)  # (Mercury's side of the capture pipe)
        heard = bytearray()
        deadline = started + 60.0
        # (it waits for the blocks and not for a time: a slow machine gets them later)
        while len(heard) < 10 * BLOCK_BYTES and time.monotonic() < deadline:
            with contextlib.suppress(BlockingIOError):
                heard += os.read(cap, 1 << 16)
            time.sleep(0.005)
        elapsed = time.monotonic() - started
        os.close(cap)
        blocks = len(heard) / BLOCK_BYTES
        assert blocks >= 10 and set(heard) == {0}, (blocks, "silence in blocks of 20 ms")
        assert blocks <= elapsed / 0.02 + 2, (blocks, elapsed, "at a sound card's pace and not faster")
        play = None
        # (the thread opens its reading end each block; the writing end can be opened once it has)
        for _ in range(50):
            try:
                play = os.open(audio.playback, os.O_WRONLY | NONBLOCK)
                break
            except OSError:
                time.sleep(0.02)
        assert play is not None
        os.write(play, b"\x01\x02\x03\x04" * 400)
        os.close(play)
        deadline = time.monotonic() + 2.0
        while audio.bytes_played < 1600 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert audio.bytes_played == 1600 and audio.player_said
    finally:
        audio.stop()
    assert out.read_bytes() == b"\x01\x02\x03\x04" * 400 and not audio.capture.exists() and not audio.playback.exists()


def test_no_daemon_of_the_tests_finds_a_player_and_the_players_are_looked_for_where_neoaprs_player_path_says(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Daemons in tests must not play the Dummy Mercury radio's beacons out of the real speakers:
    tests/conftest.py points NEOAPRS_PLAYER_PATH at a folder that is not there.
    """
    assert player_command() is None
    aplay = tmp_path / ("aplay.exe" if sys.platform == "win32" else "aplay")
    aplay.write_text("")
    aplay.chmod(0o755)
    monkeypatch.setenv("NEOAPRS_PLAYER_PATH", str(tmp_path))
    found = player_command()
    assert found is not None and os.path.samefile(found[0], aplay), (
        "(Windows names the file in its own case: the same file, not the same text)"
    )
    assert found[1:] == ["-q", "-t", "raw", "-f", "S32_LE", "-r", "8000", "-c", "1", "-"]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes: POSIX")
def test_the_speakers_audio_says_once_when_there_is_no_player_and_plays_nothing(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="neoaprs.mercury")
    audio = SpeakerAudio(tmp_path, player=lambda: None)
    assert audio.prepare()
    audio.start()
    try:
        play = None
        for _ in range(50):
            try:
                play = os.open(audio.playback, os.O_WRONLY | NONBLOCK)
                break
            except OSError:
                time.sleep(0.02)
        assert play is not None
        os.write(play, SILENCE)
        os.write(play, SILENCE)
        os.close(play)
        deadline = time.monotonic() + 2.0
        while not audio.player_said and time.monotonic() < deadline:
            time.sleep(0.02)
    finally:
        audio.stop()
    assert audio.bytes_played == 0 and caplog.text.count("no player for the Dummy Mercury radio's audio") == 1


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes: POSIX")
def test_the_speakers_audio_plays_again_after_a_stop_and_never_runs_two_clocks(tmp_path: Path) -> None:
    out = tmp_path / "heard.raw"
    audio = SpeakerAudio(
        tmp_path,
        player=lambda: [
            sys.executable,
            "-c",
            "import sys; open(sys.argv[1], 'wb').write(sys.stdin.buffer.read())",
            str(out),
        ],
    )

    def hand_over(data: bytes) -> None:
        play = None
        for _ in range(100):
            try:
                play = os.open(audio.playback, os.O_WRONLY | NONBLOCK)
                break
            except OSError:
                time.sleep(0.02)
        assert play is not None
        os.write(play, data)
        os.close(play)
        deadline = time.monotonic() + 3.0
        while audio.bytes_played < len(data) and time.monotonic() < deadline:
            time.sleep(0.02)

    def clocks() -> int:
        return len([t for t in threading.enumerate() if t.name == "mercury-speaker-audio"])

    assert audio.prepare()
    audio.start()
    # (Mercury came back without a stop in between)
    audio.start()
    try:
        assert clocks() == 1
        hand_over(b"\x01\x02\x03\x04" * 100)
        assert audio.bytes_played == 400 and audio.player_said
    finally:
        audio.stop()
    assert clocks() == 0 and not audio.player_said
    audio.bytes_played = 0
    assert audio.prepare()
    audio.start()
    try:
        hand_over(b"\x05\x06\x07\x08" * 100)
        assert audio.bytes_played == 400, "the radio's second run is heard as the first was"
    finally:
        audio.stop()
    assert out.read_bytes() == b"\x05\x06\x07\x08" * 100


async def test_our_position_is_withheld_from_the_internet_while_any_radio_that_is_on_is_a_dummy_and_not_for_one_that_is_off(
    tmp_path: Path, fast: None
) -> None:
    dummy = Env(
        tmp_path / "dummy",
        radio=False,
        settings={"fm/enabled": "false", "hf/enabled": "true", "hf/profile": "dummy-hf"},
    )
    dummy.mercury._finder = lambda: None
    await dummy.start()
    assert dummy.ctl.igate.made_up(), "the Dummy Mercury radio, with the FM radio off"
    await dummy.stop()
    air = fakemercury.Air(frame_sec=0.2)
    await air.start()
    # (a leftover Dummy profile of the FM radio, which is off)
    real = Env(tmp_path / "real", radio=False, hf=air.station(), settings={"tnc/profile": "dummy"})
    await real.start()
    assert not real.ctl.igate.made_up(), "the real Mercury radio alone"
    await real.stop()
    await air.aclose()


@pytest.mark.parametrize("leave", [{"hf_profile": "mercury"}, {"hf_enabled": False, "fm_enabled": True}])
async def test_a_dummy_hf_radio_that_stops_being_one_takes_its_stations_and_what_was_being_sent_to_them_along(
    tmp_path: Path, fast: None, caplog: pytest.LogCaptureFixture, leave: dict[str, object]
) -> None:
    """Nothing made up stays once a real radio is on: when the radio gets another type or is
    switched off, its stations go with the messages to them, so that no retry can hold the real
    channel."""
    caplog.set_level(logging.INFO, logger="neoaprs")
    e = Env(
        tmp_path,
        radio=False,
        settings={
            "station/call": ME,
            "fm/enabled": "false",
            "hf/enabled": "true",
            "hf/profile": "dummy-hf",
            "station/lat": "60.17",
            "station/lon": "24.94",
            "messages/alert": "false",
        },
    )
    # (no program at all: the speaker is a nice-to-have, and the dummy works without it)
    e.mercury._finder = lambda: None
    await e.start()
    await until_started(lambda: e.hf.state is Source.State.CONNECTED)
    for _ in range(400):
        e.now.advance(10)  # type: ignore[attr-defined]
        await asyncio.sleep(0.01)
        if sum(1 for s in e.ctl.stationbook.stations() if s.call.startswith("Q")) >= 3:
            break
    assert any(s.call.startswith("Q") for s in e.ctl.stationbook.stations())
    # (one that does not answer: the message stays being sent)
    kuopio = await e.ctl.messaging.send("Q1KUO", "hello Kuopio")
    real = await e.ctl.messaging.send("OH2REAL", "a real station")
    assert kuopio.state == "sending" and real.state == "sending"
    made_up = sorted(s.call for s in e.ctl.stationbook.stations() if s.call.startswith("Q"))
    assert await e.ctl.change_config(lambda c: replace(c, station_comment="still a Dummy"))
    assert getattr(e.ctl.messaging.get(kuopio.id), "state", "") == "sending", (
        "a save that leaves the radio a Dummy cancels nothing"
    )
    assert made_up and set(made_up) <= {s.call for s in e.ctl.stationbook.stations()}, (
        "and forgets none of its stations"
    )
    assert await e.ctl.change_config(lambda c: replace(c, **leave))
    await until(lambda: e.ctl.messaging.get(kuopio.id) is None)
    assert getattr(e.ctl.messaging.get(real.id), "state", "") == "sending", (
        "a message to a real station is the operator's to cancel"
    )
    assert [s.call for s in e.ctl.stationbook.stations() if s.call.startswith("Q")] == [], (
        "the made-up stations are gone"
    )
    await until(lambda: "forgot what radio 2 made up" in caplog.text)
    radio = e.ctl.radios.get(HF_ID)
    assert radio is not None and not (radio.spec.enabled and radio.rtype.dummy) and radio.line is e.hf, (
        "the same radio and the same line, a Dummy no longer"
    )
    await e.stop()


async def test_an_fm_dummy_radio_that_stops_being_one_takes_its_stations_along(
    tmp_path: Path, fast: None, caplog: pytest.LogCaptureFixture
) -> None:
    """The stations the plain Dummy radio made up go with it, though their calls are made round the
    station: the radio that heard them is the one that leaves."""
    caplog.set_level(logging.INFO, logger="neoaprs.pretend")
    e = Env(
        tmp_path,
        radio=False,
        settings={
            "tnc/profile": "dummy",
            "station/lat": "60.2231",
            "station/lon": "24.7152",
            "messages/alert": "false",
        },
    )
    await e.start()
    for _ in range(400):
        e.now.advance(10)  # type: ignore[attr-defined]
        await asyncio.sleep(0.01)
        if sum(1 for s in e.ctl.stationbook.stations() if s.call.startswith("Q")) >= 3:
            break
    heard = sorted(s.call for s in e.ctl.stationbook.stations() if s.call.startswith("Q"))
    assert len(heard) >= 3
    sent = await e.ctl.messaging.send(heard[0], "to a made-up station of the FM Dummy")
    radio = e.ctl.radios.get(FM_ID)
    assert radio is not None and radio.rtype.dummy and radio.driver_key == "tnc"
    assert await e.ctl.change_config(lambda c: replace(c, tnc_profile="kiss"))
    assert not radio.rtype.dummy
    await until(lambda: e.ctl.messaging.get(sent.id) is None)
    assert not {s.call for s in e.ctl.stationbook.stations() if s.call.startswith("Q")}
    await until(lambda: "forgot what radio 1 made up" in caplog.text)
    db = e.ctl.store.db
    assert db is not None

    def left(c: sqlite3.Connection) -> tuple[int, int, int, int]:
        one = lambda q: int(c.execute(q).fetchone()[0])  # noqa: E731
        return (
            one("SELECT COUNT(*) FROM packet WHERE radio = 1"),
            one("SELECT COUNT(*) FROM station WHERE call LIKE 'Q%'"),
            one("SELECT COUNT(*) FROM station_radio WHERE radio_id = 1"),
            one("SELECT COUNT(*) FROM message WHERE radio = 1 OR to_call LIKE 'Q%'"),
        )

    assert await db.read(left) == (0, 0, 0, 0), "nothing of it stays in the database to come back after a restart"
    await e.stop()


def _made_up_left(c: sqlite3.Connection) -> tuple[int, int, int, int]:
    one = lambda q: int(c.execute(q).fetchone()[0])  # noqa: E731
    return (
        one("SELECT COUNT(*) FROM packet WHERE radio = 1"),
        one("SELECT COUNT(*) FROM station WHERE call LIKE 'Q%'"),
        one("SELECT COUNT(*) FROM station_radio WHERE radio_id = 1"),
        one("SELECT COUNT(*) FROM message WHERE radio = 1 OR to_call LIKE 'Q%'"),
    )


@pytest.mark.parametrize("leave", ["off", "removed"])
async def test_what_a_dummy_radio_that_is_off_or_removed_left_behind_goes_at_the_next_start(
    tmp_path: Path, fast: None, monkeypatch: pytest.MonkeyPatch, leave: str
) -> None:
    """An earlier version kept what a Dummy radio made up after the radio was switched off or removed: the next
    start takes it away, in memory and in the database."""
    e = Env(
        tmp_path, radio=False, settings={"tnc/profile": "dummy", "station/lat": "60.2231", "station/lon": "24.7152"}
    )
    await e.start()
    for _ in range(400):
        e.now.advance(10)  # type: ignore[attr-defined]
        await asyncio.sleep(0.01)
        if sum(1 for s in e.ctl.stationbook.stations() if s.call.startswith("Q")) >= 3:
            break
    heard = sorted(s.call for s in e.ctl.stationbook.stations() if s.call.startswith("Q"))
    assert len(heard) >= 3
    await e.ctl.messaging.send(heard[0], "to a made-up station")
    with monkeypatch.context() as m:
        m.setattr(type(e.ctl), "_leave_dummy", lambda self, was: None)  # as the earlier version did
        assert await e.ctl.change_config(lambda c: replace(c, fm_enabled=False))
        if leave == "removed":
            assert await e.ctl.remove_radio(FM_ID)
    await e.stop()
    db = sqlite3.connect(tmp_path / "neoaprs.sqlite")
    before = _made_up_left(db)
    db.close()
    assert before[0] > 0 and before[1] > 0 and before[3] > 0, "the earlier version left it behind"
    again = Env(tmp_path, radio=False, operator=False)
    await again.start()
    store = again.ctl.store.db
    assert store is not None
    await until(lambda: not any(s.call.startswith("Q") for s in again.ctl.stationbook.stations()))
    await until(lambda: not any(r.to_call.startswith("Q") for r in again.ctl.messaging.records()))
    assert await store.read(_made_up_left) == (0, 0, 0, 0)
    await again.stop()
