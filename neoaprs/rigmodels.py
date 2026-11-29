"""The radio models the carried rigctld knows, as rigmodels.json lists them (scripts/gen-rigmodels).

Plain values and a read of the packaged file; the program and its command line are hamlib.py's."""

import functools
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

DUMMY = 1
MODELS_FILE = Path(__file__).with_name("rigmodels.json")
# the serial speeds the Speed choice offers, where a model's range has them
STANDARD_SPEEDS = (300, 600, 1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200, 230400)

Handshake = Literal["none", "xonxoff", "hardware"]
Line = Literal["", "rts", "dtr"]
STATUSES = ("Alpha", "Untested", "Beta", "Stable")


@dataclass(frozen=True)
class RigModel:
    id: int
    maker: str
    name: str
    status: str
    speeds: tuple[int, int]
    handshake: Handshake
    ptt_data: bool
    ptt: bool = True  # the model can key the radio by its control

    def takes(self, speed: int) -> bool:
        """Whether the Speed choice offers this speed for the model."""
        return speed in STANDARD_SPEEDS and self.speeds[0] <= speed <= self.speeds[1]


def model_of(record: dict[str, object]) -> RigModel:
    """Return the model of one record of rigmodels.json; raise ValueError for a record that is not one."""
    speeds = record["speeds"]
    handshake = record["handshake"]
    if (
        not isinstance(speeds, list)
        or len(speeds) != 2
        or not all(isinstance(speed, int) for speed in speeds)
        or handshake not in ("none", "xonxoff", "hardware")
        or record["status"] not in STATUSES
    ):
        raise ValueError(f"not a model record: {record}")
    return RigModel(
        id=int(str(record["id"])),
        maker=str(record["maker"]),
        name=str(record["name"]),
        status=str(record["status"]),
        speeds=(speeds[0], speeds[1]),
        handshake=handshake,
        ptt_data=record["ptt_data"] is True,
        ptt=record.get("ptt", True) is True,
    )


def load(path: Path) -> tuple[str, dict[int, RigModel]]:
    """Return the Hamlib version a model file was made from and its models by id."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return str(data["hamlib"]), {model.id: model for model in map(model_of, data["models"])}


@functools.cache
def models() -> dict[int, RigModel]:
    """Return the models of the shipped rigctld by id, the Dummy (1) among them."""
    return load(MODELS_FILE)[1]
