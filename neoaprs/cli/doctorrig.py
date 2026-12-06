"""The doctor's lines for the radios' control: whether the operator's rigctld or flrig answers, and whether a
radio model's rigctld and CAT port are there. The doctor starts no rigctld: a running daemon holds the radio."""

import asyncio
import os
import sys
from pathlib import Path

from neoaprs import hamlib
from neoaprs.cli.radiosettings import type_or_none
from neoaprs.config import Config
from neoaprs.radiospec import log_name
from neoaprs.rigcontrol import RigSpec, backend_of, spec_of
from neoaprs.rigmodels import models
from neoaprs.rigptt import RigRefused

Line = tuple[str, str, str]  # status, text, fix


async def _answers(spec: RigSpec) -> str:
    """Return why the operator's program does not answer, "" when it does (the keyer's question while idle)."""
    try:
        await backend_of(spec, Path()).ptt().probe()
    except RigRefused as e:
        return str(e)
    except Exception as e:
        return f"{type(e).__name__}: {e}"
    return ""


def _program_line(name: str, rig: RigSpec) -> Line:
    what = f"radio {name} controlled through {rig.kind} at {rig.host}:{rig.port}"
    why = asyncio.run(_answers(rig))
    if not why:
        return ("ok", f"{what}: it answers", "")
    return (
        "warn",
        f"{what}: it does not answer ({why})",
        f"start {rig.kind} (it is not started by NeoAPRS), or correct the address in the radio's Radio control",
    )


def _model_line(name: str, rig: RigSpec, system: str) -> Line:
    model = models().get(rig.model) if rig.model is not None else None
    what = f"radio {name} controlled by NeoAPRS's rigctld as {model.maker} {model.name}" if model else f"radio {name}"
    if hamlib.find() is None:
        return (
            "warn",
            f"{what}: this installation has no rigctld",
            "install NeoAPRS from its AppImage, .deb or installer",
        )
    if not rig.cat_port:
        return ("warn", f"{what}: no CAT port is chosen", "choose the CAT port in the radio's settings")
    if system != "win32" and not os.path.exists(rig.cat_port):
        return ("warn", f"{what}: the CAT port {rig.cat_port} is not there", "plug in the radio's USB cable")
    return ("ok", f"{what} on {rig.cat_port}", "")


def check_rig_controls(config: Config | None, system: str | None = None) -> list[Line]:
    """Return a line for each radio on with a control (the Dummy's left out)."""
    found = []
    radios = config.radios if config is not None else ()
    for spec in config.enabled_radios if config is not None else ():
        # a type this NeoAPRS does not know is the radio check's line (radiosettings.type_or_none)
        if type_or_none(spec) is None or (rig := spec_of(spec)) is None or rig.kind == "dummy":
            continue
        name = log_name(spec, radios)
        found.append(
            _model_line(name, rig, system or sys.platform) if rig.kind == "hamlib" else _program_line(name, rig)
        )
    return found
