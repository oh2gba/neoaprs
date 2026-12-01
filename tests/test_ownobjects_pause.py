"""Pausing and resuming an object of ours (neoaprs/services/ownobjects.py) on a stub FM line, a real
log and a held clock: a paused object is kept but never sent, over a restart too; resume sends it at
once and starts its decay again; a kill of a paused object still goes out.
"""

from pathlib import Path

import pytest

from neoaprs.ownobject import OwnError
from neoaprs.services.ownobjects import MAX_OBJECTS
from neoaprs.source import Source
from tests.test_ownobjects import Rig, rig_at

DAY = 24 * 3600


@pytest.fixture
async def rig(tmp_path: Path) -> Rig:
    return await rig_at(tmp_path)


async def test_a_paused_object_is_never_sent_and_the_pause_itself_sends_nothing(rig: Rig) -> None:
    rig.make(comment="Rescue 1")
    rig.run(60)
    assert rig.offsets() == [0, 60]
    paused = rig.objects.pause("LEADER")
    assert paused.paused and paused.alive and rig.objects.get("LEADER") == paused
    assert rig.objects.next_at("LEADER") is None and rig.changed[-1] == paused
    rig.run(DAY // 4)
    assert rig.offsets() == [0, 60], "no kill and no live frame while paused"


async def test_a_pause_while_the_first_frame_waits_for_the_radio_sends_nothing_when_it_is_back(rig: Rig) -> None:
    rig.tnc.state = Source.State.SILENT
    rig.make()
    rig.run(30)
    rig.objects.pause("LEADER")
    rig.tnc.state = Source.State.CONNECTED
    rig.run(3600)
    assert rig.tnc.sent == []


async def test_resume_sends_at_once_and_the_decay_starts_again(rig: Rig) -> None:
    rig.make()
    rig.run(900)
    assert rig.offsets() == [0, 60, 180, 420, 900]
    rig.objects.pause("LEADER")
    rig.run(1000)
    resumed = rig.objects.resume("LEADER")
    assert not resumed.paused and resumed.sent == 0
    rig.run(200)
    assert rig.offsets() == [0, 60, 180, 420, 900, 1900, 1960, 2080]
    assert all(info.startswith(b";LEADER   *") for _, info in rig.sent)


async def test_a_resume_soon_after_a_packet_waits_a_minute_from_it_as_a_change_does(rig: Rig) -> None:
    rig.make()
    rig.run(0)
    rig.objects.pause("LEADER")
    rig.run(20)
    rig.objects.resume("LEADER")
    rig.run(200)
    assert rig.offsets() == [0, 60, 120]


async def test_pausing_a_paused_one_or_resuming_a_live_one_changes_nothing(rig: Rig) -> None:
    live = rig.make()
    assert rig.objects.resume("LEADER") == live
    paused = rig.objects.pause("LEADER")
    told = len(rig.changed)
    assert rig.objects.pause("LEADER") == paused and len(rig.changed) == told


async def test_one_being_killed_cannot_be_paused_or_resumed_and_an_unknown_one_is_an_error(rig: Rig) -> None:
    rig.make()
    rig.run(0)
    rig.objects.kill("LEADER")
    for act in (rig.objects.pause, rig.objects.resume):
        with pytest.raises(OwnError) as e:
            act("LEADER")
        assert (e.value.code, e.value.params) == ("object.killing", {"name": "LEADER"})
        with pytest.raises(OwnError) as e:
            act("NOBODY")
        assert e.value.code == "object.unknown"


async def test_a_change_to_a_paused_object_is_kept_and_sent_on_resuming(rig: Rig) -> None:
    rig.make(comment="one")
    rig.run(0)
    rig.objects.pause("LEADER")
    changed = rig.make(comment="two")
    assert changed.paused and changed.comment == "two"
    rig.run(3600)
    assert [info[-3:] for _, info in rig.sent] == [b"one"]
    rig.objects.resume("LEADER")
    rig.run(0)
    assert [info[-3:] for _, info in rig.sent] == [b"one", b"two"]


async def test_a_kill_of_a_paused_object_that_was_sent_goes_out_three_times(rig: Rig) -> None:
    rig.make()
    rig.run(0)
    rig.objects.pause("LEADER")
    rig.run(600)
    killed = rig.objects.kill("LEADER")
    assert killed is not None and not killed.paused
    rig.run(600)
    assert [(t, info[:11]) for t, info in rig.sent] == [
        (0, b";LEADER   *"),
        (600, b";LEADER   _"),
        (660, b";LEADER   _"),
        (780, b";LEADER   _"),
    ]
    assert rig.objects.get("LEADER") is None


async def test_a_kill_of_a_paused_object_never_sent_removes_it_at_once(rig: Rig) -> None:
    rig.tnc.state = Source.State.SILENT
    rig.make()
    rig.objects.pause("LEADER")
    rig.tnc.state = Source.State.CONNECTED
    assert rig.objects.kill("LEADER") is None and rig.objects.get("LEADER") is None
    rig.run(600)
    assert rig.tnc.sent == []


async def test_a_paused_object_keeps_its_place_in_the_limit(rig: Rig) -> None:
    for number in range(MAX_OBJECTS):
        rig.make(f"OBJ{number}")
        rig.objects.pause(f"OBJ{number}")
    with pytest.raises(OwnError) as e:
        rig.make("ONE MORE")
    assert e.value.code == "object.full"


async def test_the_pause_is_kept_over_a_restart_and_nothing_goes_out_after_it(tmp_path: Path) -> None:
    first = await rig_at(tmp_path)
    first.make()
    first.make("OTHER")
    first.run(60)
    first.objects.pause("LEADER")
    await first.settled()
    await first.objects.stop()
    assert {o.name: o.paused for o in await first.log.objects()} == {"LEADER": True, "OTHER": False}

    second = await Rig(first.log, first.clock).start()
    assert second.objects.get("LEADER").paused  # type: ignore[union-attr]
    second.run(DAY // 4)
    assert second.sent and all(info.startswith(b";OTHER") for _, info in second.sent)
    second.objects.resume("LEADER")
    await second.settled()
    assert {o.name: o.paused for o in await second.log.objects()} == {"LEADER": False, "OTHER": False}
    before = len(second.sent)
    second.run(0)
    assert [info[:7] for _, info in second.sent[before:]] == [b";LEADER"]


async def test_resume_while_receive_only_is_refused_as_a_change_is_and_pause_is_taken(tmp_path: Path) -> None:
    rig = await rig_at(tmp_path)
    rig.make()
    rig.run(0)
    rig.set(station_transmit=False)
    assert rig.objects.pause("LEADER").paused
    with pytest.raises(OwnError) as e:
        rig.objects.resume("LEADER")
    assert e.value.code == "transmit.off" and rig.objects.get("LEADER").paused  # type: ignore[union-attr]
    rig.set(station_transmit=True)
    rig.run(3600)
    assert rig.offsets() == [0], "back on the air, it stays paused until resumed"


async def test_a_change_to_a_paused_object_is_taken_while_receive_only_and_one_to_a_live_object_is_not(
    tmp_path: Path,
) -> None:
    rig = await rig_at(tmp_path)
    rig.make()
    rig.make("OTHER")
    rig.run(0)
    rig.objects.pause("LEADER")
    rig.set(station_transmit=False)
    went = rig.offsets()
    changed = rig.make(comment="moved")
    assert changed.paused and changed.comment == "moved" and rig.objects.get("LEADER") == changed
    with pytest.raises(OwnError) as e:
        rig.make("OTHER", comment="moved")
    assert e.value.code == "transmit.off"
    with pytest.raises(OwnError) as e:
        rig.make("NEW")
    assert e.value.code == "transmit.off", "a new one is no paused one"
    rig.run(3600)
    assert rig.offsets() == went, "nothing more went"
