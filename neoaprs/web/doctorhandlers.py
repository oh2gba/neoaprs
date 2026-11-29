"""Command handler for `doctor_run`: the check of this computer that `neoaprs doctor` prints, for a window of the page.

Importing this module registers it; handlers.py imports it.
"""

import asyncio
import logging
import platform
from pathlib import Path
from typing import TYPE_CHECKING, Any
from weakref import WeakKeyDictionary

from neoaprs import PROGRAM, VERSION
from neoaprs.controller import Controller

from .dispatch import Ctx, command
from .doctorwire import DoctorRun

if TYPE_CHECKING:
    from neoaprs.cli.doctor import Finding

log = logging.getLogger("neoaprs.web")

# the run going on for each daemon; a page that asks meanwhile is given its result
_runs: "WeakKeyDictionary[Controller, asyncio.Task[dict[str, Any]]]" = WeakKeyDictionary()


def header() -> str:
    return f"{PROGRAM} {VERSION} on {platform.system()} {platform.release()} ({platform.machine()})"


def summary(findings: "list[Finding]") -> str:
    failed = sum(f.status == "fail" for f in findings)
    warned = sum(f.status == "warn" for f in findings)
    return f"{failed} to fix, {warned} to look at" if failed or warned else "all is well"


async def result(data: Path) -> dict[str, Any]:
    # imported here: a daemon that is never asked does not load the checks
    from neoaprs.cli import doctor

    try:
        findings = await asyncio.to_thread(doctor.diagnose, data, window=False)
    except Exception as e:
        log.exception("doctor: the check stopped")
        findings = [doctor.Finding("fail", f"the check stopped: {type(e).__name__}: {e}", "the log says where")]
    return {
        "type": "doctor_result",
        "header": header(),
        "lines": [{"status": f.status, "text": f.text, "fix": f.fix} for f in findings],
        "summary": summary(findings),
    }


@command(DoctorRun)
async def doctor_run(ctx: Ctx, cmd: DoctorRun) -> None:
    # Never refused: what the doctor says is for the operator wherever the page is.
    run = _runs.get(ctx.ctl)
    if run is None or run.done():
        run = _runs[ctx.ctl] = asyncio.create_task(result(ctx.ctl.data_dir))
    ctx.conn.send(await asyncio.shield(run))
