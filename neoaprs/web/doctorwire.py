"""Wire models of the check of this computer from the page (`doctor_run`, answered by `doctor_result`)."""

from typing import Literal

from pydantic import Field

from .wirebase import _Command, _Message, _Model


class DoctorRun(_Command):
    """Runs `neoaprs doctor` on the daemon's data folder, as the command line would, and answers the page that asked with `doctor_result`. While a run goes on, a second `doctor_run`, from any page, gets
    the same result. Nothing is changed: the database is read, the serial ports are listed and none is opened. Never refused, also from a page of another device."""

    cmd: Literal["doctor_run"]


class DoctorLine(_Model):
    """One finding of the check, as the doctor prints it."""

    status: Literal["ok", "warn", "fail"] = Field(description="`ok`, `warn` (to look at) or `fail` (to fix)")
    text: str = Field(
        description="the finding, in English with the ports and paths of this computer (the doctor's own text)"
    )
    fix: str = Field(description="what to do about it, in English; empty for a line that is `ok`")


class DoctorResultMsg(_Message):
    """The answer to `doctor_run`: what `neoaprs doctor` prints, for the page to show as it is (English, the one text of the daemon a page shows unchanged)."""

    type: Literal["doctor_result"]
    header: str = Field(
        description="the first line: the program, its version and the system (`NeoAPRS 0.31.0 on Linux 6.12 (x86_64)`)"
    )
    lines: list[DoctorLine] = Field(description="every finding in the doctor's order")
    summary: str = Field(description="the last line: `1 to fix, 2 to look at`, or `all is well`")
