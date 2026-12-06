"""Tests for the message alert (neoaprs/services/alerts.py): the command runs once for the first
copy of a message to us, with sender, text, time and id in its environment, and not for other
traffic."""

import asyncio
import logging
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest

from neoaprs.alertcommand import LINUX_POPUP, POPUP_COMMAND, WINDOWS_POPUP
from neoaprs.config import MAX_ALERT_COMMAND, Config
from neoaprs.message import MessageRecord
from neoaprs.pref import Fired
from neoaprs.services.alerts import Alerts, alert_environment
from tests.support.alertcmd import (
    MISSING_STATUS,
    SHORT_TIMEOUT_SEC,
    SURVIVOR_AFTER_SEC,
    TIMEOUT_SEC,
    WINDOWS,
    failing,
    missing_notifier,
    not_a_program,
    starting_a_survivor,
    then_succeeds,
    writing,
    writing_titled,
)
from tests.support.air import message_info, on_air, said
from tests.support.clock import FixedClock
from tests.support.env import Env, idle_for, ON_AIR, remember_stop, until
from tests.support.files import until_written


def record(text: str = "Moi, tulossa kahville?", msg_id: str | None = "12") -> MessageRecord:
    return MessageRecord(0, FixedClock()(), "in", "OH2RDG-7", "OH2GBA", text, msg_id, "received")


class Rig:
    def __init__(
        self,
        tmp_path: Path,
        command: str | None = None,
        timeout_sec: float = TIMEOUT_SEC,
        popup: str | None = None,
        **changes: object,
    ) -> None:
        self.out = tmp_path / "alert.txt"
        self.config: Config = replace(
            ON_AIR,
            **{
                "messages_alert_command": command if command is not None else writing(self.out),
                "messages_alert_command_on": True,
                "messages_alert_popup": False,
                **changes,
            },
        )  # type: ignore[arg-type]
        self.clock = FixedClock()
        self.alerts = Alerts(lambda: self.config, self.clock, timeout_sec, can_popup=lambda: True, popup=popup)
        # what the alerts logged while they ran: the reason when the command left no file
        self.logged: list[str] = []
        remember_stop(self.alerts.stop)

    async def finished(self) -> None:
        collect = _Collect(self.logged)
        logging.getLogger("neoaprs.alerts").addHandler(collect)
        try:
            await asyncio.gather(*self.alerts._tasks, return_exceptions=True)
        finally:
            logging.getLogger("neoaprs.alerts").removeHandler(collect)

    def written(self) -> list[str]:
        assert self.out.is_file(), f"the alert command wrote no file; the alerts logged: {self.logged or 'nothing'}"
        return self.out.read_text(encoding="utf-8").splitlines()


class _Collect(logging.Handler):
    def __init__(self, lines: list[str]) -> None:
        super().__init__(logging.DEBUG)
        self.lines = lines

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(f"{record.levelname} {record.getMessage()}")


async def test_the_command_runs_with_the_sender_the_text_the_time_and_the_id_in_its_environment(tmp_path: Path) -> None:
    rig = Rig(tmp_path)
    rig.alerts.alert(record())
    await rig.finished()
    assert rig.written() == ["OH2RDG-7", "Moi, tulossa kahville?", "2026-10-21T12:00:00Z", "12", "end"]


async def test_a_message_without_an_id_has_an_empty_id_and_odd_text_stays_text(tmp_path: Path) -> None:
    rig = Rig(tmp_path)
    rig.alerts.alert(record("$(touch pwned); `id` \"quoted\" 'x' ; rm -rf ~ åäö", None))
    await rig.finished()
    assert rig.written() == [
        "OH2RDG-7",
        "$(touch pwned); `id` \"quoted\" 'x' ; rm -rf ~ åäö",
        "2026-10-21T12:00:00Z",
        "",
        "end",
    ]
    assert not (tmp_path / "pwned").exists() and not Path("pwned").exists(), (
        "the text is data in the environment, never shell"
    )


def test_the_environment_is_the_few_names_a_desktop_program_needs_and_the_six_variables_and_nothing_of_the_daemons(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SECRET_OF_THE_DAEMON", "x")
    monkeypatch.setenv("CREDENTIALS_DIRECTORY", "/run/credentials")
    monkeypatch.setenv("DBUS_SESSION_BUS_ADDRESS", "unix:path=/run/user/1000/bus")
    monkeypatch.setenv("XDG_RUNTIME_DIR", "/run/user/1000")
    env = alert_environment(record("a\0b"))
    assert (
        env["NEOAPRS_TEXT"] == "ab"
        and env["DBUS_SESSION_BUS_ADDRESS"] == "unix:path=/run/user/1000/bus"
        and env["XDG_RUNTIME_DIR"] == "/run/user/1000"
    )
    assert "SECRET_OF_THE_DAEMON" not in env and "CREDENTIALS_DIRECTORY" not in env
    assert sorted(k for k in env if k.startswith("NEOAPRS_")) == [
        "NEOAPRS_AT",
        "NEOAPRS_FROM",
        "NEOAPRS_KIND",
        "NEOAPRS_MSG_ID",
        "NEOAPRS_TEXT",
        "NEOAPRS_TITLE",
    ]
    assert (env["NEOAPRS_KIND"], env["NEOAPRS_TITLE"]) == ("message", "APRS message from OH2RDG-7")


async def test_the_alert_of_a_station_runs_the_same_command_with_its_own_kind_and_title_and_needs_no_source_tick(
    tmp_path: Path,
) -> None:
    fired = Fired("OH2XYZ", "within", "OH2XYZ is 8.2 km from you", FixedClock()(), 8.2)
    rig = Rig(tmp_path, command=writing_titled(tmp_path / "alert.txt"))
    rig.alerts.station(fired)
    await rig.finished()
    assert rig.written() == [
        "station",
        "APRS alert: OH2XYZ",
        "OH2XYZ",
        "OH2XYZ is 8.2 km from you",
        "2026-10-21T12:00:00Z",
        "",
        "end",
    ]
    rig.out.unlink()
    rig.config = replace(rig.config, messages_alert=False, messages_chat_alert=False)
    rig.alerts.station(fired)
    await rig.finished()
    assert rig.out.exists(), "an alert set on a station always notifies"


async def test_messages_unticked_a_blank_command_or_the_command_unticked_runs_nothing(tmp_path: Path) -> None:
    for changes in (
        {"messages_alert": False},
        {"messages_alert_command": "   "},
        {"messages_alert_command_on": False},
    ):
        rig = Rig(tmp_path, **changes)
        rig.alerts.alert(record())
        await rig.finished()
        assert not rig.out.exists()


async def test_the_setting_is_read_at_each_message(tmp_path: Path) -> None:
    rig = Rig(tmp_path, messages_alert=False)
    rig.alerts.alert(record())
    rig.config = replace(rig.config, messages_alert=True)
    rig.alerts.alert(record("second"))
    await rig.finished()
    assert rig.written()[1] == "second"


async def test_a_query_is_answered_and_not_announced(tmp_path: Path) -> None:
    rig = Rig(tmp_path)
    for text in ("?APRSP", " ?aprss ", "?APRS?", "?PING?"):
        rig.alerts.alert(record(text))
    await rig.finished()
    assert not rig.out.exists()


async def test_a_failing_command_is_told_once_an_hour_and_harms_nothing(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, "neoaprs.alerts")
    rig = Rig(tmp_path, command=failing(3, "no display"))
    for _ in range(3):
        rig.alerts.alert(record())
        await rig.finished()
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1 and "status 3" in warnings[0].getMessage() and "no display" in warnings[0].getMessage()
    rig.clock.advance(3599)
    rig.alerts.alert(record())
    await rig.finished()
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 1
    rig.clock.advance(1)
    rig.alerts.alert(record())
    await rig.finished()
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 2
    assert any("no display" in r.getMessage() for r in caplog.records if r.levelno == logging.DEBUG), (
        "the output is in the log at DEBUG"
    )
    rig.config = replace(rig.config, messages_alert_command=writing(rig.out))  # the next message works again
    rig.alerts.alert(record("fine"))
    await rig.finished()
    assert rig.written()[1] == "fine"


async def test_a_command_that_cannot_start_is_a_failure_not_a_crash(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, "neoaprs.alerts")
    rig = Rig(tmp_path, command=not_a_program())
    rig.alerts.alert(record())
    await rig.finished()
    assert any(f"status {MISSING_STATUS}" in r.getMessage() for r in caplog.records)


@pytest.mark.slow("runs a daemon with its radios and services through its loop")
async def test_a_command_that_runs_out_of_time_is_killed_with_what_it_started(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, "neoaprs.alerts")
    marker = tmp_path / "survivor"
    rig = Rig(tmp_path, command=starting_a_survivor(marker, SURVIVOR_AFTER_SEC), timeout_sec=SHORT_TIMEOUT_SEC)
    rig.alerts.alert(record())
    await rig.finished()
    assert any(f"did not end within {SHORT_TIMEOUT_SEC:g} s" in r.getMessage() for r in caplog.records)
    # (the time the survivor would have taken to write its marker is the point)
    await asyncio.sleep(SURVIVOR_AFTER_SEC + 1.0)
    assert not marker.exists(), "the sleep the shell started was killed with it"


async def test_only_a_few_alerts_run_at_once(tmp_path: Path) -> None:
    rig = Rig(tmp_path, command="sleep 0.3")
    for n in range(9):
        rig.alerts.alert(replace(record(), from_call=f"OH2AA{n}"))
    assert len(rig.alerts._tasks) == 5
    await rig.alerts.stop()


async def test_alerts_from_the_air_are_told_a_few_a_minute_of_one_sender_and_in_all(tmp_path: Path) -> None:
    rig = Rig(tmp_path, command="true")
    told: list[str] = []
    rig.alerts._start = lambda command, env, what: told.append(env["NEOAPRS_FROM"])  # type: ignore[method-assign]
    for n in range(20):
        rig.alerts.alert(replace(record(), text=f"line {n}"))
        rig.alerts.group(replace(record(), from_call="OH2CQ", to_call="CQ", text=f"cq {n}"))
    assert told == ["OH2RDG-7", "OH2CQ"] * 3, "three a minute of one sender"
    for n in range(20):
        rig.alerts.alert(replace(record(), from_call=f"OH2AA{n}"))
    assert len(told) == 10, "ten a minute in all"
    rig.clock.advance(61)
    rig.alerts.alert(record())
    assert told[-1] == "OH2RDG-7" and len(told) == 11, "a minute later one is told again"


def test_the_popup_of_each_system_is_silent_takes_the_variables_and_is_data_never_interpolated() -> None:
    assert POPUP_COMMAND == (WINDOWS_POPUP if WINDOWS else LINUX_POPUP)
    assert (
        "$NEOAPRS_TITLE" in LINUX_POPUP
        and "$NEOAPRS_TEXT" in LINUX_POPUP
        and "suppress-sound:true" in LINUX_POPUP
        and "paplay" not in LINUX_POPUP
    )
    assert (
        "$env:NEOAPRS_TITLE" in WINDOWS_POPUP
        and "$env:NEOAPRS_TEXT" in WINDOWS_POPUP
        and "silent" in WINDOWS_POPUP
        and "SystemSounds" not in WINDOWS_POPUP
        and "%" not in WINDOWS_POPUP
    )
    assert "APRS message from" not in LINUX_POPUP + WINDOWS_POPUP, (
        "the title is the alert's own: the alert of a station is no message"
    )
    assert "\n" not in WINDOWS_POPUP and len(WINDOWS_POPUP) <= MAX_ALERT_COMMAND


# ---- inside the daemon: which messages get here --------------------------------------------------


async def started(tmp_path: Path) -> tuple[Env, Path]:
    e = Env(tmp_path)
    out = tmp_path / "alert.txt"
    await e.start()
    await e.until_usable()
    assert await e.ctl.save_config(
        replace(e.ctl.config, messages_alert_command=writing(out), messages_alert_command_on=True)
    )
    return e, out


async def test_a_message_to_us_runs_the_alert_once_for_the_first_copy_only(tmp_path: Path) -> None:
    e, out = await started(tmp_path)
    e.feed(on_air("OH2RDG-7", message_info("OH2GBA", "Moi!", "12")))
    assert (await until_written(out)).splitlines() == ["OH2RDG-7", "Moi!", "2026-10-21T12:00:00Z", "12", "end"]
    assert (await said(e))[0].tnc2().endswith("::OH2RDG-7 :ack12"), "and it is acked as before"
    out.unlink()
    # The same message by another digipeater: acked again, kept and announced once
    e.now.advance(15)  # type: ignore[attr-defined]
    e.feed(on_air("OH2RDG-7", message_info("OH2GBA", "Moi!", "12"), path="OH2RCH-3*"))
    await until(lambda: e.tnc.stats.packets == 2)
    await idle_for(0.4)
    assert not out.exists(), "the second copy runs nothing"
    await e.stop()


async def test_what_is_not_a_message_to_us_runs_nothing(tmp_path: Path) -> None:
    e, out = await started(tmp_path)
    assert await e.ctl.save_config(replace(e.ctl.config, messages_chat_alert=False))
    e.feed(on_air("OH2XYZ", message_info("BLN1", "Road closed", "5")))  # a bulletin
    e.feed(on_air("OH2XYZ", message_info("QST", "Club news")))  # a group message
    e.feed(on_air("OH2RDG", message_info("OH2GBA", "?APRSP")))  # a query
    # a message to somebody else, overheard
    e.feed(on_air("OH2RDG", message_info("OH2ABC", "Hello Pekka", "3")))
    await until(lambda: e.tnc.stats.packets == 4)
    await idle_for(0.4)
    assert not out.exists()
    e.feed(on_air("OH2RDG", message_info("OH2GBA-9", "not ours", "4")))  # another SSID is another station
    e.feed(on_air("OH2RDG", message_info("OH2GBA", "Now it is for us")))
    assert (await until_written(out)).splitlines()[1] == "Now it is for us"
    await e.stop()


async def test_a_broken_command_does_not_harm_the_daemon_and_the_message_is_kept_and_acked(tmp_path: Path) -> None:
    e = Env(tmp_path)
    await e.start()
    await e.until_usable()
    assert await e.ctl.save_config(
        replace(e.ctl.config, messages_alert_command="exit 9", messages_alert_command_on=True)
    )
    e.feed(on_air("OH2RDG", message_info("OH2GBA", "Moi!", "12")))
    # (said() blocks the loop: it comes after the packet was heard)
    await until(lambda: e.tnc.stats.packets == 1)
    [ack] = await said(e)
    assert ack.tnc2().endswith(":ack12")
    await until(lambda: [m.text for m in e.ctl.messaging.records()] == ["Moi!"])
    await e.stop()


async def test_the_clock_of_a_message_is_the_time_it_was_heard(tmp_path: Path) -> None:
    e, out = await started(tmp_path)
    e.now.advance(timedelta(hours=3, minutes=7, seconds=5).total_seconds())  # type: ignore[attr-defined]
    e.feed(on_air("OH2RDG", message_info("OH2GBA", "Late")))
    assert (await until_written(out)).splitlines()[2] == "2026-10-21T15:07:05Z"
    await e.stop()


async def test_a_step_that_fails_fails_the_command_even_when_a_later_step_succeeds(tmp_path: Path) -> None:
    """The line runs under set -e: `notify-send ...; paplay ...` with no notify-send must not count
    as ran because the sound played."""
    alerts = Alerts(
        lambda: replace(
            ON_AIR, messages_alert_command=then_succeeds(missing_notifier()), messages_alert_command_on=True
        ),
        clock=FixedClock(),
        timeout_sec=TIMEOUT_SEC,
    )
    outcome = await alerts.test()
    ok, text = outcome.ok, outcome.short
    assert not ok
    assert text.startswith(f"exit code {MISSING_STATUS}")


# ---- the pop-up, the sources and the ticks ------------------------------------------------------


def titled(path: Path) -> str:
    return writing_titled(path)


async def test_the_popup_shows_where_it_is_ticked_and_the_computer_has_one_and_is_no_command(tmp_path: Path) -> None:
    out = tmp_path / "popup.txt"
    rig = Rig(tmp_path, popup=titled(out), messages_alert_popup=True, messages_alert_command_on=False)
    rig.alerts.alert(record())
    await rig.finished()
    assert out.read_text().splitlines()[:3] == ["message", "APRS message from OH2RDG-7", "OH2RDG-7"]
    assert not rig.out.exists(), "the command is not ticked: it did not run"
    out.unlink()
    rig.config = replace(rig.config, messages_alert_popup=False)
    rig.alerts.alert(record())
    await rig.finished()
    assert not out.exists(), "Notification unticked"
    rig.config = replace(rig.config, messages_alert_popup=True)
    rig.alerts = Alerts(lambda: rig.config, rig.clock, TIMEOUT_SEC, can_popup=lambda: False, popup=titled(out))
    remember_stop(rig.alerts.stop)
    rig.alerts.alert(record())
    await rig.finished()
    assert not out.exists(), "a computer without a desktop has no pop-up whatever is ticked"


async def test_the_popup_and_the_command_both_run_for_one_alert_and_are_two_runs(tmp_path: Path) -> None:
    out = tmp_path / "popup.txt"
    rig = Rig(tmp_path, popup=titled(out), messages_alert_popup=True)
    rig.alerts.alert(record())
    await rig.finished()
    assert out.exists() and rig.out.exists()


async def test_a_line_of_a_cq_chat_tells_as_a_chat_and_follows_the_chats_tick(tmp_path: Path) -> None:
    rig = Rig(tmp_path, command=titled(tmp_path / "alert.txt"))
    rig.alerts.group(record("CQ CQ de OH2RDG"))
    await rig.finished()
    assert rig.written()[:2] == ["chat", "CQ chat: OH2RDG-7"]
    rig.out.unlink()
    rig.config = replace(rig.config, messages_chat_alert=False)
    rig.alerts.group(record("again"))
    await rig.finished()
    assert not rig.out.exists()


async def test_the_chats_tick_covers_sked_and_the_messages_tick_does_not(tmp_path: Path) -> None:
    from neoaprs.chat import Line

    line = Line(1, FixedClock()(), "OH2XYZ", "Moi")
    rig = Rig(tmp_path, command=titled(tmp_path / "alert.txt"), messages_alert=False)
    rig.alerts.chat([line])
    await rig.finished()
    assert rig.written()[:2] == ["chat", "Sked: OH2XYZ"]
    rig.out.unlink()
    rig.config = replace(rig.config, messages_chat_alert=False, messages_alert=True)
    rig.alerts.chat([line])
    await rig.finished()
    assert not rig.out.exists()


async def test_a_reply_of_neo_tells_as_a_message_and_follows_the_messages_tick(tmp_path: Path) -> None:
    from neoaprs.neo import Line as NeoLine

    line = NeoLine(3, FixedClock()(), "neo", "It is in Settings")
    rig = Rig(tmp_path, command=titled(tmp_path / "alert.txt"), messages_chat_alert=False)
    rig.alerts.neo([line])
    await rig.finished()
    assert rig.written()[:4] == ["message", "Neo", "Neo", "It is in Settings"]
    rig.out.unlink()
    rig.config = replace(rig.config, messages_alert=False, messages_chat_alert=True)
    rig.alerts.neo([line])
    await rig.finished()
    assert not rig.out.exists()


async def test_the_test_of_the_popup_runs_it_whatever_is_ticked_and_has_no_answer_where_there_is_none(
    tmp_path: Path,
) -> None:
    out = tmp_path / "popup.txt"
    rig = Rig(tmp_path, popup=titled(out), messages_alert_popup=False)
    assert (await rig.alerts.test_popup()).ok
    assert out.read_text().splitlines()[:3] == ["message", "APRS message from NEOAPRS", "NEOAPRS"]
    none = Alerts(lambda: rig.config, rig.clock, TIMEOUT_SEC, can_popup=lambda: False, popup=titled(out))
    with pytest.raises(ValueError, match="no pop-up here"):
        await none.test_popup()
    assert none.popup_possible is False


async def test_a_group_line_heard_on_the_air_tells_through_the_daemon(tmp_path: Path) -> None:
    e, out = await started(tmp_path)
    e.feed(on_air("OH2XYZ", message_info("CQ", "Anybody on?")))
    assert (await until_written(out)).splitlines()[:2] == ["OH2XYZ", "Anybody on?"]
    await e.stop()


def test_which_computers_have_a_popup() -> None:
    from neoaprs.services.alerts import popup_possible

    has = lambda name: f"/usr/bin/{name}"  # noqa: E731
    session = {"WAYLAND_DISPLAY": "wayland-0"}
    assert popup_possible("win32", {}, lambda name: None)
    assert popup_possible("linux", session, has)
    assert popup_possible(
        "linux", {"DBUS_SESSION_BUS_ADDRESS": "unix:path=/x"}, lambda n: has(n) if n == "kdialog" else None
    )
    assert not popup_possible("linux", {}, has), "no desktop's session: a service on a bare machine, a container"
    assert not popup_possible("linux", session, lambda name: None), "no notifier"
    assert not popup_possible("darwin", session, has), "a Mac: its own pop-up is not used"
