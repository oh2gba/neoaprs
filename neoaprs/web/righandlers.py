"""Command handlers of a radio's control: the models it can be, a frequency chosen, and a test of it.

A radio's frequency is the rig's: a choice is sent to the radio, with the mode its settings name, and once the radio's next reading confirms it, that
frequency is stored as the operator's last one; a choice ends following the radio's timetable. Nothing here judges a
frequency.
"""

import asyncio
import functools
import logging
import weakref
from collections.abc import Callable
from typing import Any

from neoaprs import hamlib
from neoaprs.childprogram import Command
from neoaprs.coded import Reason
from neoaprs.radioregistry import LiveRadio
from neoaprs.radiospec import RadioError
from neoaprs.rigbackends import RigReading
from neoaprs.rigcontrol import RigControl, rig_mode_of
from neoaprs.rigmodels import DUMMY, STANDARD_SPEEDS, RigModel, models

from .dispatch import Ctx, UserError, command
from .radiohandlers import named_radio
from .radiowire import RadioDial, RadioRigTest, RigModels

log = logging.getLogger("neoaprs.web")

UNTESTED = ("Alpha", "Untested")
# the carried rigctld, None for an installation without one (a wheel)
finder: Callable[[], Command | None] = hamlib.find

_testing: "weakref.WeakKeyDictionary[RigControl, asyncio.Task[RigReading | Reason]]" = weakref.WeakKeyDictionary()
_storing: set["asyncio.Task[None]"] = set()


def model_row(model: RigModel) -> dict[str, Any]:
    return {
        "id": model.id,
        "maker": model.maker,
        "model": model.name,
        "untested": model.status in UNTESTED,
        "ptt": model.ptt,
        "rts": model.handshake != "hardware",
        "speeds": [speed for speed in STANDARD_SPEEDS if model.takes(speed)],
    }


@functools.cache
def model_rows() -> tuple[dict[str, Any], ...]:
    """Return every model but the Dummy, by maker and then model."""
    chosen = (model for model in models().values() if model.id != DUMMY)
    return tuple(model_row(m) for m in sorted(chosen, key=lambda m: (m.maker.casefold(), m.name.casefold(), m.id)))


def rig_models(carried: bool) -> dict[str, Any]:
    """Return the `rig_models` message: no model where no rigctld is carried."""
    return {"type": "rig_models", "hamlib": hamlib.VERSION, "models": list(model_rows()) if carried else []}


def controlled(ctx: Ctx, name: str, id: int) -> tuple[LiveRadio[Any], RigControl]:
    """Return the radio and its running control; raise `radio.unknown`, `radio.off` or `dial.not_controlled`."""
    radio = named_radio(ctx, name, id)
    if not radio.spec.enabled:
        raise UserError(
            f"{name}: radio {radio.name} is off: turn it on first",
            "radio.off",
            params={"name": radio.name, "radio": id},
        )
    control = getattr(radio.driver, "control", None)
    if not isinstance(control, RigControl):
        raise UserError(
            f"{name}: radio {radio.name} has no radio control running",
            "dial.not_controlled",
            params={"name": radio.name, "radio": id},
        )
    return radio, control


@command(RigModels)
async def rig_models_asked(ctx: Ctx, cmd: RigModels) -> None:
    ctx.conn.send(rig_models(finder() is not None))


@command(RadioDial)
async def radio_dial(ctx: Ctx, cmd: RadioDial) -> None:
    radio, control = controlled(ctx, cmd.cmd, cmd.radio)
    if not radio.rtype.can.dial:
        raise UserError(
            f"{cmd.cmd}: the frequency of radio {radio.name} is not chosen here",
            "dial.not_controlled",
            params={"name": radio.name, "radio": radio.id},
        )
    if await control.set_dial(cmd.hz, rig_mode_of(radio.spec)):
        raise UserError(
            f"{cmd.cmd}: radio {radio.name} is still changing to the frequency chosen before",
            "dial.busy",
            params={"name": radio.name, "radio": radio.id},
        )
    jobs = [_store(ctx, radio, control.settled())]
    if ctx.ctl.timetables.picked(radio.spec):
        jobs.append(_unfollow(ctx, radio))
    for job in jobs:
        task = asyncio.get_running_loop().create_task(job, name="rig-dial-store")
        _storing.add(task)
        task.add_done_callback(_storing.discard)


async def _unfollow(ctx: Ctx, radio: LiveRadio[Any]) -> None:
    """A frequency chosen by hand takes the tick from the radio's timetable; one not stored leaves it followed."""
    try:
        stored = await ctx.ctl.save_radio_settings(radio.id, {"timetable_on": "false"})
    except RadioError as e:
        log.info("radio %s: the timetable is still followed: %s", radio.name, e)
        stored = None
    if stored is False:
        log.warning("radio %s: the end of following the timetable could not be stored", radio.name)
    if not stored:
        ctx.ctl.timetables.forget(radio.id)


async def _store(ctx: Ctx, radio: LiveRadio[Any], settled: "asyncio.Future[int | None]") -> None:
    """Store the frequency the radio confirmed as the operator's last choice; nothing for one dropped or refused."""
    if (hz := await settled) is None:
        return
    try:
        stored = await ctx.ctl.save_radio_settings(radio.id, {"dial": str(hz)})
    except RadioError as e:
        log.info("radio %s: the frequency set (%d Hz) is not stored: %s", radio.name, hz, e)
        return
    if not stored:
        log.warning("radio %s: the frequency set (%d Hz) could not be stored", radio.name, hz)


@command(RadioRigTest)
async def radio_rig_test(ctx: Ctx, cmd: RadioRigTest) -> None:
    radio, control = controlled(ctx, cmd.cmd, cmd.radio)
    if control.on_air():
        ctx.conn.send({"type": "rig_test", "radio": radio.id, "code": "radio.transmitting", "hz": None, "mode": ""})
        return
    result = await asyncio.shield(_test(control))
    if isinstance(result, RigReading):
        answer = {"code": "radio.rig_answers", "hz": result.hz, "mode": result.mode}
    else:
        answer = {"code": "radio.rig_no_answer", "hz": None, "mode": ""}
    ctx.conn.send({"type": "rig_test", "radio": radio.id, **answer})


def _test(control: RigControl) -> "asyncio.Task[RigReading | Reason]":
    """Return the test of the control on its way, started if none is: tests asked meanwhile share it."""
    task = _testing.get(control)
    if task is None:
        task = _testing[control] = asyncio.get_running_loop().create_task(control.test(), name="rig-test")
        task.add_done_callback(functools.partial(_tested, control))
    return task


def _tested(control: RigControl, task: "asyncio.Task[RigReading | Reason]") -> None:
    if _testing.get(control) is task:
        del _testing[control]
    if not task.cancelled() and (error := task.exception()) is not None:
        log.error("the test of %s failed", control.describe(), exc_info=error)
