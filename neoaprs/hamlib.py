"""Hamlib's rigctld as NeoAPRS carries it: the pin, the radio models it knows and its command line.

Only the shipped rigctld is used, never one from the PATH; scripts/build-hamlib builds it from the pin
and scripts/gen-rigmodels writes rigmodels.json from what it says."""

from pathlib import Path

from .bundled import tools_dir
from .childprogram import Command, found, program_file
from .rigmodels import DUMMY as DUMMY
from .rigmodels import MODELS_FILE as MODELS_FILE
from .rigmodels import STATUSES as STATUSES
from .rigmodels import Handshake as Handshake
from .rigmodels import Line as Line
from .rigmodels import RigModel as RigModel
from .rigmodels import load as load
from .rigmodels import model_of as model_of
from .rigmodels import models as models

VERSION = "4.7.2"
SOURCE_URL = f"https://github.com/Hamlib/Hamlib/releases/download/{VERSION}/hamlib-{VERSION}.tar.gz"
SOURCE_SHA256 = "ae1fcf2dbc80ea0786ea8f047b09399c3f7737d1930442f61a031708ed33e88f"
PREVIOUS_VERSION = "4.7.1"
PREVIOUS_SHA256 = "d197a08a3d5d936d7571ae573f745bbba619e88998742c8267e3fcb0fb3d5974"

NAME = "rigctld"
FOLDER = "hamlib"
LOOPBACK = "127.0.0.1"
# With the cache on, f and t answer the value just set (src/rig.c:827, src/conf.c:140); the poll
# thread would turn it back on (src/event.c:86). Yaesu's band-stack recall brings the band's stored
# mode (rigs/yaesu/newcat.c:1384).
CONF = ("cache_timeout=0", "poll_interval=0", "disable_yaesu_bandselect=1")


def expected_program(tools: Path | None = None) -> Path:
    return (tools if tools is not None else tools_dir()) / FOLDER / program_file(NAME)


def find(tools: Path | None = None) -> Command | None:
    """Return the shipped rigctld, or None if this installation has none (a wheel)."""
    return found(expected_program(tools))


def line_states(handshake: Handshake, line: Line) -> list[str]:
    """Return the -C tokens that hold RTS and DTR low, leaving out the keying line and a hardware
    handshake's RTS, which rig_open refuses to set (src/rig.c:1241-1272)."""
    if line == "rts" and handshake == "hardware":
        raise ValueError("RTS is the handshake line of this model and cannot key it")
    states = []
    if line != "rts" and handshake != "hardware":
        states.append("rts_state=OFF")
    if line != "dtr":
        states.append("dtr_state=OFF")
    return states


def command(program: Command, model: RigModel, cat_port: str, speed: int | None, port: int, line: Line) -> list[str]:
    """Return the command line of rigctld for this model on CAT_PORT, listening on 127.0.0.1:PORT.

    No -s without a speed (the model's default); -P and -p only when the CAT port's RTS or DTR keys."""
    if not cat_port:
        raise ValueError("a CAT port is needed")
    if not 0 < port < 65536:
        raise ValueError(f"not a TCP port: {port}")
    if speed is not None and speed <= 0:
        raise ValueError(f"not a speed: {speed}")
    states = line_states(model.handshake, line)
    argv = [*program, "-m", str(model.id), "-r", cat_port]
    if speed is not None:
        argv += ["-s", str(speed)]
    argv += ["-T", LOOPBACK, "-t", str(port)]
    if line:
        argv += ["-P", line.upper(), "-p", cat_port]
    return [*argv, "-C", ",".join((*CONF, *states))]
