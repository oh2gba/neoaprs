"""Our status report: when it is sent, and what it says.

The text is `status/template` filled with the dial of the radio it goes on (`status/source` `rig`), or
`station/status` (`text`). A report goes out per radio in its interval's slot, after the radio's random pause.
"""

import logging
import re
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Literal

from neoaprs import ax25, pause
from neoaprs.beaconrule import beacon_interval, send_on_radios
from neoaprs.clock import Clock, StepWatch, utcnow
from neoaprs.coded import Reason
from neoaprs.config import STATUS_SENT, STATUS_TEXT, Config, radio_state_key
from neoaprs.configstatus import MAX_STATUS, fill_template
from neoaprs.configtypes import over_the_air_problem
from neoaprs.interlock import Interlock
from neoaprs.radiodial import Dial, mhz_text
from neoaprs.radiospec import RadioId, live
from neoaprs.services.beacon import Beacon
from neoaprs.services.beaconframe import BeaconError, BeaconFrames, air_of
from neoaprs.services.common import ConfigSource, Radio, is_pick
from neoaprs.services.memory import Memory, Remembered, stamp
from neoaprs.services.radioset import NO_RADIO, AirRadio, RadioPick, first_sender
from neoaprs.tasks import TaskSet, every

log = logging.getLogger("neoaprs.status")

POLL_SEC = 30.0
TICK_SEC = 1.0
NO_TEXT = Reason("there is no status text", "status.no_text")
NO_DIAL = Reason("the radio's frequency is not known", "status.no_dial")
RigState = Literal["off", "on", "unused"]
DialOn = Callable[[RadioId], Dial | None]
_SPACES = re.compile(" {2,}")


def no_dial(radio: RadioId) -> Dial | None:
    return None


def memory_key_of(radio: RadioId) -> str:
    """Return the memory row holding when the last status went out on the radio."""
    return radio_state_key(radio, "status_last_sent_at")


def freq_text(hz: int) -> str:
    """Return the frequency as `14.074 MHz`, rounded to the kHz."""
    return f"{mhz_text(hz)} MHz"


def rig_text(template: str, dial: Dial | None) -> str:
    """Return the template filled with the dial; without one {freq} and {mode} are empty and the spaces
    they leave folded."""
    freq, mode = ("", "") if dial is None else (freq_text(dial.hz), dial.mode)
    text = fill_template(template, freq, mode)
    return _SPACES.sub(" ", text).strip() if not (freq and mode) else text


def clipped(text: str, max_length: int = MAX_STATUS) -> str:
    """Return the text cut to `max_length`; anything but allowed printable ASCII becomes `?`."""
    return "".join(c if over_the_air_problem(c) == "" else "?" for c in text)[:max_length]


class RigStatus:
    def __init__(
        self,
        radios: RadioPick | Radio,
        config: ConfigSource,
        frames: BeaconFrames | Beacon,
        clock: Clock = utcnow,
        poll_sec: float = POLL_SEC,
        memory: Memory | None = None,
        tick_sec: float = TICK_SEC,
        dial: DialOn = no_dial,
    ) -> None:
        self._radios = radios
        self._config = config
        self._interlock = Interlock(config)
        self._frames = frames.frames if isinstance(frames, Beacon) else frames
        self._old = isinstance(frames, Beacon) or not is_pick(radios)
        self.clock = clock
        self.poll_sec = poll_sec
        self.tick_sec = tick_sec
        self._dial = dial
        self.jitter: pause.Draw = pause.draw
        self._started: datetime | None = None
        self._steps = StepWatch()
        # when each radio was first seen usable in this run
        self._up_at: dict[RadioId, datetime] = {}
        # by radio: the drawn pause of the current wait as a share of the most, the wait's slot and
        # how late in it the report may go, the slot of the latest timed report, no new try before a time
        self._shares: dict[RadioId, float] = {}
        self._slots: dict[RadioId, tuple[datetime, float]] = {}
        self._anchors: dict[RadioId, datetime] = {}
        self._retry_at: dict[RadioId, datetime] = {}
        # when the latest report went out, restored after a restart
        self.last_sent_at: datetime | None = None
        # what it said; empty until one has gone
        self.last_text = ""
        # what the latest report on each radio said, for ?APRSS there
        self._said: dict[RadioId, str] = {}
        # when the latest report went out on each radio, restored after a restart
        self.sent_on: dict[RadioId, datetime] = {}
        # radio with no send yet: the station's latest report when it joined; counted from there
        self._joined: dict[RadioId, datetime | None] = {}
        # last logged reason a report was not sent on each radio (NO_RADIO under 0)
        self._told: dict[RadioId, str] = {}
        self._remembered = Remembered(memory)
        self._tasks = TaskSet(log, "status")

    # ---- the life
    async def start(self) -> None:
        if self._tasks:
            return
        # nothing sent in this run: the stored row is the latest
        if self.last_sent_at is None and not self.last_text:
            self.last_sent_at = await self._remembered.get_time(STATUS_SENT, self.clock())
            self.last_text = await self._remembered.get(STATUS_TEXT) or ""
        if is_pick(self._radios):
            for spec in live(self._config().radios):
                if (
                    spec.id not in self.sent_on
                    and (at := await self._remembered.get_time(memory_key_of(spec.id), self.clock())) is not None
                ):
                    self.sent_on[spec.id] = at
        self._started = self.clock()
        self._steps.forward(self.clock)
        self._tasks.spawn(self._run(), "rigstatus")
        self._tasks.spawn(every(self.tick_sec, self._tick, "the status timer"), "rigstatus-tick")

    async def stop(self) -> None:
        await self._tasks.cancel_all()
        await self._remembered.flush()

    async def _run(self) -> None:
        await every(self.poll_sec, self.poll, "the status poll", at_start=True)

    @property
    def frames(self) -> BeaconFrames:
        """The station's frame maker."""
        return self._frames

    def _radio(self) -> AirRadio | None:
        """Return the radio ?APRSS uses when none is named: first sender or old-shape radio."""
        return first_sender(self._radios) if is_pick(self._radios) else air_of(self._radios, self._config, old=True)

    def _targets(self, c: Config) -> list[tuple[RadioId, AirRadio | None, int]]:
        """Return the target radios with each one's interval in minutes.

        The radio is None for one the registry does not run."""
        if not is_pick(self._radios):
            radio = air_of(self._radios, self._config, old=True)
            return [(radio.id, radio, c.status_interval_min)]
        found: list[tuple[RadioId, AirRadio | None, int]] = []
        for id in send_on_radios("status", c.radios):
            spec = c.radio(id)
            found.append(
                (
                    id,
                    self._radios.get(id),
                    c.status_interval_min if spec is None else beacon_interval(c.status_interval_min, spec),
                )
            )
        return found

    def _counts_from(self, id: RadioId, now: datetime) -> datetime | None:
        """Return when the radio's interval counts from: its last timed slot or send, else when it joined.

        None means due from the start; a time after `now` (the clock was set back since) counts for nothing."""
        if (own := self._anchors.get(id) or self.sent_on.get(id)) is not None and own <= now:
            return own
        joined = self._joined.setdefault(id, self.last_sent_at)
        return joined if joined is None or joined <= now else None

    def _due_at(self, id: RadioId, radio: AirRadio | None, minutes: int) -> datetime:
        """Return when the radio's next timed report goes: in its slot, never before the start, after its pause."""
        now = self.clock()
        if self._started is None or now < self._started:  # a clock set back starts the wait anew
            self._started = now
            self._up_at.clear()
        since = self._counts_from(id, now)
        slot = self._started if since is None else max(since + timedelta(minutes=minutes), self._started)
        most = 0 if radio is None else radio.limits.beacon_jitter_sec
        if most > 0 and id not in self._shares:
            self._shares[id] = pause.share(self.jitter, most)
        delay = pause.capped(self._shares.get(id, 0.0), most, minutes * 60)
        if radio is not None and radio.usable:
            self._up_at.setdefault(id, now)
        if (
            came := self._up_at.get(id)
        ) is not None and came > slot + delay:  # it came up late: the pause counts from then
            slot = came
        self._slots[id] = (slot, min(most, minutes * 60))
        return slot + delay

    def on_radio(self, id: RadioId) -> tuple[datetime | None, datetime | None, int]:
        """Return the radio's last send, its next timed send, and its interval in minutes.

        The next send is None if not timed; the interval is 0 if the status does not go there."""
        c = self._config()
        spec = c.radio(id)
        minutes = (
            next((m for target, _, m in self._targets(c) if target == id), 0)
            if spec is not None and spec.enabled and not spec.removed
            else 0
        )
        last = self.sent_on.get(id)
        timed = minutes > 0 and c.beacon_on and c.status_choice != "off" and last is not None
        radio = next((radio for target, radio, _ in self._targets(c) if target == id), None)
        return last, self._due_at(id, radio, minutes) if timed else None, minutes

    # ---- one poll
    async def poll(self) -> None:
        """Send a report on each radio whose time has come."""
        self._offer(self._config())

    def _tick(self) -> None:
        """Send what is due between polls."""
        c = self._config()
        if c.beacon_on:
            self._offer(c, ticked=True)

    def text_on(self, c: Config, radio: RadioId) -> str:
        """Return the status text for the radio; empty for none (off, or no text)."""
        if c.status_choice == "text":
            return c.station_status
        if c.status_choice != "rig":
            return ""
        return clipped(rig_text(c.status_template, self._dial(radio)))

    @property
    def rig_state(self) -> RigState:
        """Whether the status is made from the radios' dials, and whether one it goes on has a dial."""
        c = self._config()
        if c.status_choice != "rig":
            return "unused"
        return "on" if any(self._dial(id) is not None for id, _, _ in self._targets(c)) else "off"

    async def send_now(self, only: RadioId | None = None) -> str:
        """Send the status now, ignoring the interval, on `only` or else on the Send on radios; return "" when sent, else the Reason."""
        c = self._config()
        if c.status_choice == "off":
            return Reason("the status is off", "status.off")
        if reason := self._interlock.refused("status"):
            return reason
        if c.status_choice == "text" and not c.station_status:
            return NO_TEXT
        if only is not None:
            return self._try(c, [(only, self._radios.get(only) if is_pick(self._radios) else self._radio())])
        return self._try(c)

    def _offer(self, c: Config, ticked: bool = False) -> None:
        """Send the report on the radios whose time has come; the timer skips a radio that refused it lately."""
        if not c.beacon_on or c.status_choice == "off":
            # beacon off means no automatic status; send_now still sends
            return
        now, targets = self.clock(), self._targets(c)
        if (step := self._steps.forward(self.clock)) and self._started is not None:
            self._started += step  # a clock stepped forward: what waits from the start keeps its wait
        for gone in self._joined.keys() - {id for id, _, _ in targets}:
            # a radio that left joins again at the next interval, not at once
            del self._joined[gone]
        due = [
            (id, radio)
            for id, radio, minutes in targets
            if self.text_on(c, id)
            and not (ticked and now < self._retry_at.get(id, now))
            and now >= self._due_at(id, radio, minutes)
        ]
        if due:
            self._try(c, due, timed=True)

    def _try(self, c: Config, targets: list[tuple[RadioId, AirRadio | None]] | None = None, timed: bool = False) -> str:
        """Send the status on each target (all targets if none given), each with its own text.

        Return "" if it went out on a radio, else the reason; each is logged once per radio."""
        if reason := self._interlock.refused("status"):
            return reason
        if targets is None:
            targets = [(id, radio) for id, radio, _ in self._targets(c)]
        if not targets:
            self._tell(0, NO_RADIO)
            return NO_RADIO
        reasons = [self._send_on(id, radio, self.text_on(c, id), timed, self._empty(c, id)) for id, radio in targets]
        return "" if "" in reasons else reasons[0]

    def _empty(self, c: Config, radio: RadioId) -> Reason:
        """Why the radio's text is empty: the status is made from a dial the radio does not have, or there is none."""
        return NO_DIAL if c.status_choice == "rig" and self._dial(radio) is None else NO_TEXT

    def _send_on(
        self, id: RadioId, radio: AirRadio | None, text: str, timed: bool = False, empty: Reason = NO_TEXT
    ) -> str:
        """Send the status on one radio; return "" when sent, else the reason (logged once)."""
        if not text:
            return self._held(id, empty, timed)
        if radio is None:
            self._tell(id, NO_RADIO)
            return NO_RADIO
        try:
            # built for this radio: no path and a frame cap on HF; None if longer than it carries
            frame = self._frames.status(text, radio)
        except BeaconError as e:
            reason = Reason.of(e, f"the settings make no status: {e}")
            self._tell(id, reason, warn=True)
            return self._held(id, reason, timed)
        if frame is None:
            return self._held(id, NO_TEXT, timed)
        if not radio.usable:
            self._tell(id, f"{radio.why_unusable()}: the status waits")
            return radio.why_unusable()
        if not radio.send_frame(frame):
            reason = Reason("the TNC did not take the status frame", "radio.not_taken", radio=radio.id, name=radio.name)
            self._tell(id, reason, warn=True)
            return self._held(id, reason, timed)
        now = self.clock()
        self.last_sent_at, self.last_text, self.sent_on[id], self._said[id] = now, text, now, text
        self._anchors[id] = pause.anchor(self._slots.pop(id, None) if timed else None, now)
        self._shares.pop(id, None)
        self._retry_at.pop(id, None)
        self._told.pop(id, None)
        self._told.pop(0, None)
        self._remembered.put(
            {
                STATUS_SENT: stamp(now),
                STATUS_TEXT: text,
                **({memory_key_of(id): stamp(now)} if is_pick(self._radios) else {}),
            }
        )
        log.info("status sent: %s", frame.tnc2())
        return ""

    def _held(self, id: RadioId, reason: str, timed: bool) -> str:
        """Return the reason; the timer does not try a refused timed report again before the next poll."""
        if timed:
            self._retry_at[id] = self.clock() + timedelta(seconds=self.poll_sec)
        return reason

    def _tell(self, id: RadioId, reason: str, warn: bool = False) -> None:
        if reason != self._told.get(id, ""):
            self._told[id] = reason
            (log.warning if warn else log.info)("no status sent: %s", reason)

    # ---- what ?APRSS answers with
    def status_frame(self, radio: AirRadio | Radio | None = None) -> ax25.Frame | None:
        """Return the last status as a frame stamped now for `radio`, or None if none was sent.

        `radio` defaults to the first sending radio. Raise BeaconError if no frame can be made."""
        if not self.last_text:
            return None
        target = self._radio() if radio is None else air_of(radio, self._config, old=self._old)
        if target is None:
            raise BeaconError.of(NO_RADIO)
        return self._frames.status(self._said.get(target.id, self.last_text), target)
