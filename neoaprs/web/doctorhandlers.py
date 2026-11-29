"""Command handler for `doctor_run`: the check of this computer that `neoaprs doctor` prints, for a window of the page.

Importing this module registers it; handlers.py imports it.
"""

import asyncio
import logging
import platform
import time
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
# the checks' thread of each daemon with what it has found so far; one at a time, also after the limit
_threads: "WeakKeyDictionary[Controller, tuple[asyncio.Future[list[Finding]], list[Finding]]]" = WeakKeyDictionary()

# the last answer of each daemon and when it came; a page that asks again sooner is given it
_last: "WeakKeyDictionary[Controller, tuple[float, dict[str, Any]]]" = WeakKeyDictionary()
AGAIN_AFTER_SEC = 2.0
now = time.monotonic

# after this the page is answered with what the checks have found and a line that says the check stopped
LIMIT_SEC = 60.0


def header() -> str:
    return f"{PROGRAM} {VERSION} on {platform.system()} {platform.release()} ({platform.machine()})"


def summary(findings: "list[Finding]") -> str:
    failed = sum(f.status == "fail" for f in findings)
    warned = sum(f.status == "warn" for f in findings)
    return f"{failed} to fix, {warned} to look at" if failed or warned else "all is well"


def _checks(ctl: Controller | None, data: Path) -> "tuple[asyncio.Future[list[Finding]], list[Finding]]":
    from neoaprs.cli import doctor

    going = _threads.get(ctl) if ctl is not None else None
    if going is None or going[0].done():
        found: list[Finding] = []
        work = asyncio.ensure_future(asyncio.to_thread(doctor.diagnose, data, window=False, found=found))
        work.add_done_callback(lambda f: f.cancelled() or f.exception())
        going = (work, found)
        if ctl is not None:
            _threads[ctl] = going
    return going


async def result(data: Path, ctl: Controller | None = None) -> dict[str, Any]:
    # imported here: a daemon that is never asked does not load the checks
    from neoaprs.cli import doctor

    work, found = _checks(ctl, data)
    try:
        async with asyncio.timeout(LIMIT_SEC):
            findings = await asyncio.shield(work)
    except TimeoutError:
        last = found[-1].text if found else "none"
        log.warning("doctor: a check did not end within %g s; the last that ended: %s", LIMIT_SEC, last)
        stopped = doctor.Finding(
            "fail", f"the check stopped: a check did not end within {LIMIT_SEC:g} s", "the log says where"
        )
        findings = [*found, stopped]
    except Exception as e:
        log.exception("doctor: the check stopped")
        findings = [doctor.Finding("fail", f"the check stopped: {type(e).__name__}: {e}", "the log says where")]
    return {
        "type": "doctor_result",
        "header": header(),
        "lines": [{"status": f.status, "text": f.text, "fix": f.fix} for f in findings],
        "summary": summary(findings),
    }


async def _run(ctl: Controller) -> dict[str, Any]:
    answer = await result(ctl.data_dir, ctl)
    _last[ctl] = (now(), answer)
    return answer


@command(DoctorRun)
async def doctor_run(ctx: Ctx, cmd: DoctorRun) -> None:
    # Never refused: what the doctor says is for the operator wherever the page is.
    run = _runs.get(ctx.ctl)
    if run is None or run.done():
        ended, answer = _last.get(ctx.ctl, (float("-inf"), None))
        if answer is not None and now() - ended < AGAIN_AFTER_SEC:
            ctx.conn.send(answer)
            return
        run = _runs[ctx.ctl] = asyncio.create_task(_run(ctx.ctl))
    ctx.conn.send(await asyncio.shield(run))
