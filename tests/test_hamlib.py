"""Tests for neoaprs/hamlib.py: the pin, the shipped rigctld's place, the model file and the command line."""

import json
import os
import re
from pathlib import Path

import pytest

from neoaprs import hamlib
from neoaprs.hamlib import RigModel

PROGRAM = ["/opt/neoaprs/tools/hamlib/rigctld"]


def model(handshake: hamlib.Handshake = "none", model_id: int = 1040) -> RigModel:
    return RigModel(model_id, "Yaesu", "FTDX-101D", "Stable", (4800, 38400), handshake, False)


def conf(argv: list[str]) -> list[str]:
    assert argv.count("-C") == 1
    return argv[argv.index("-C") + 1].split(",")


def test_the_pin_is_a_release_of_the_releases_page_with_its_digest_and_the_one_before() -> None:
    assert hamlib.VERSION == "4.7.2"
    assert hamlib.SOURCE_URL == "https://github.com/Hamlib/Hamlib/releases/download/4.7.2/hamlib-4.7.2.tar.gz"
    assert re.fullmatch(r"[0-9a-f]{64}", hamlib.SOURCE_SHA256)
    assert re.fullmatch(r"[0-9a-f]{64}", hamlib.PREVIOUS_SHA256) and hamlib.PREVIOUS_SHA256 != hamlib.SOURCE_SHA256
    numbers = [tuple(int(part) for part in v.split(".")) for v in (hamlib.PREVIOUS_VERSION, hamlib.VERSION)]
    assert numbers[0] < numbers[1]


@pytest.mark.parametrize(
    ("line", "handshake", "states"),
    [
        ("", "none", ["rts_state=OFF", "dtr_state=OFF"]),
        ("", "xonxoff", ["rts_state=OFF", "dtr_state=OFF"]),
        ("", "hardware", ["dtr_state=OFF"]),
        ("rts", "none", ["dtr_state=OFF"]),
        ("rts", "xonxoff", ["dtr_state=OFF"]),
        ("dtr", "none", ["rts_state=OFF"]),
        ("dtr", "xonxoff", ["rts_state=OFF"]),
        ("dtr", "hardware", []),
    ],
)
def test_each_row_of_the_line_state_table_holds_low_every_line_but_the_keying_and_the_handshake(
    line: hamlib.Line, handshake: hamlib.Handshake, states: list[str]
) -> None:
    argv = hamlib.command(PROGRAM, model(handshake), "/dev/ttyUSB0", None, 40123, line)
    assert conf(argv) == [*hamlib.CONF, *states]
    assert conf(argv)[:3] == ["cache_timeout=0", "poll_interval=0", "disable_yaesu_bandselect=1"]
    if line:
        at = argv.index("-P")
        assert argv[at : at + 4] == ["-P", line.upper(), "-p", "/dev/ttyUSB0"]
    else:
        assert "-P" not in argv and "-p" not in argv


def test_rts_of_the_cat_port_is_refused_for_a_model_whose_handshake_is_rts() -> None:
    with pytest.raises(ValueError, match="handshake"):
        hamlib.command(PROGRAM, model("hardware"), "/dev/ttyUSB0", None, 40123, "rts")


def test_the_line_listens_on_the_loopback_alone_and_names_the_model_port_and_speed_only_when_chosen() -> None:
    argv = hamlib.command(PROGRAM, model(), "COM12", None, 40123, "")
    assert argv == [
        *PROGRAM,
        "-m",
        "1040",
        "-r",
        "COM12",
        "-T",
        "127.0.0.1",
        "-t",
        "40123",
        "-C",
        "cache_timeout=0,poll_interval=0,disable_yaesu_bandselect=1,rts_state=OFF,dtr_state=OFF",
    ]
    assert "-s" not in argv
    with_speed = hamlib.command(PROGRAM, model(), "COM12", 38400, 40123, "dtr")
    assert with_speed[with_speed.index("-s") + 1] == "38400"
    for line in (argv, with_speed):
        assert line[line.index("-T") + 1] == "127.0.0.1"
        assert not any(word in ("localhost", "0.0.0.0", "::") for word in line)  # noqa: S104  (what must never be there)
        assert "auto_power_on" not in " ".join(line)


@pytest.mark.parametrize(("cat_port", "speed", "port"), [("", None, 4532), ("COM3", 0, 4532), ("COM3", None, 0)])
def test_a_line_without_a_cat_port_or_with_a_speed_or_port_that_is_none_is_refused(
    cat_port: str, speed: int | None, port: int
) -> None:
    with pytest.raises(ValueError):
        hamlib.command(PROGRAM, model(), cat_port, speed, port, "")


def test_the_shipped_rigctld_is_found_in_its_folder_of_the_tools_and_nowhere_else(tmp_path: Path) -> None:
    assert hamlib.find(tmp_path) is None
    program = tmp_path / "hamlib" / ("rigctld.exe" if os.name == "nt" else "rigctld")
    program.parent.mkdir()
    program.write_bytes(b"")
    program.chmod(0o755)
    assert hamlib.find(tmp_path) == [str(program)]


def test_the_models_are_those_of_the_file_with_the_dummy_and_every_record_is_whole() -> None:
    models = hamlib.models()
    version, again = hamlib.load(hamlib.MODELS_FILE)
    assert version == hamlib.VERSION and again == models
    assert models[hamlib.DUMMY].name == "Dummy"
    for found in models.values():
        assert found.status in hamlib.STATUSES and found.handshake in ("none", "xonxoff", "hardware")
        assert found.id == hamlib.DUMMY or 0 < found.speeds[0] <= found.speeds[1]
        assert not found.ptt_data or found.ptt


def test_a_record_that_is_not_a_model_is_refused(tmp_path: Path) -> None:
    good = {"id": 5, "maker": "M", "name": "N", "status": "Stable", "speeds": [1200, 9600], "handshake": "none"}
    assert hamlib.model_of({**good, "ptt_data": True}) == RigModel(5, "M", "N", "Stable", (1200, 9600), "none", True)
    for wrong in ({"status": "Buggy"}, {"handshake": "CTS/RTS"}, {"speeds": [1200]}, {"speeds": ["1200", 9600]}):
        with pytest.raises(ValueError):
            hamlib.model_of({**good, "ptt_data": False, **wrong})
    file = tmp_path / "rigmodels.json"
    file.write_text(json.dumps({"hamlib": "9.9.9", "models": [{**good, "ptt_data": False, "ptt": False}]}))
    assert hamlib.load(file) == ("9.9.9", {5: RigModel(5, "M", "N", "Stable", (1200, 9600), "none", False, False)})
