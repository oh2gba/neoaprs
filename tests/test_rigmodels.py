"""Tests for scripts/gen-rigmodels and the neoaprs/rigmodels.json it writes, from saved rigctld -l and -u
texts of the pinned build; no test starts rigctld."""

import importlib.machinery
import importlib.util
import io
import json
import tarfile
from pathlib import Path
from types import ModuleType

import pytest

from neoaprs import hamlib
from tests.conftest import ROOT

SCRIPT = ROOT / "scripts" / "gen-rigmodels"

LISTING = """\
 Rig #  Mfg                    Model                   Version         Status      Macro
     1  Hamlib                 Dummy                   20240709.0      Stable      RIG_MODEL_DUMMY
     2  Hamlib                 NET rigctl              20250211.0      Stable      RIG_MODEL_NETRIGCTL
  1040  Yaesu                  FTDX-101D               20241118.22     Stable      RIG_MODEL_FTDX101D
  1051  Yaesu                  FTX-1                   20251224.0      Beta        RIG_MODEL_FTX1
  2031  Kenwood                TS-590S                 20250515.18     Stable      RIG_MODEL_TS590S
"""
VERSION_LINE = "rigctld Hamlib 4.7.2 2026-06-21T13:07:37Z SHA=40f63488f 64-bit\n"


def dump(
    model_id: int, name: str, maker: str, port: str, serial: str = "", status: str = "Stable", ptt: str = "Y"
) -> str:
    """The lines of `rigctld -m ID -u` that the generator reads, in the order and form of tests/dumpcaps.c."""
    return (
        f"Caps dump for model: {model_id}\nModel name:\t{name}\nMfg name:\t{maker}\n"
        f"Hamlib version:\tHamlib 4.7.2 2026-06-21T13:07:37Z SHA=40f63488f 64-bit\nBackend version:\t20241118.22\n"
        f"Backend copyright:\tLGPL\nBackend status:\t{status}\nRig type:\tOther Receiver Transmitter Transceiver \n"
        f"PTT type:\tNone\nDCD type:\tNone\nPort type:\t{port}\n{serial}"
        "Write delay: 0ms, timeout 2000ms, 3 retry\nPost write delay: 5ms\n"
        f"Can set Frequency:\tY\nCan get Frequency:\tY\nCan set PTT:\t{ptt}\nCan get PTT:\tY\n"
    )


DUMPS = {
    1: dump(1, "Dummy", "Hamlib", "None"),
    2: dump(2, "NET rigctl", "Hamlib", "Network link"),
    1040: dump(1040, "FTDX-101D", "Yaesu", "RS-232", "Serial speed: 4800..38400 baud, 8N2, ctrl=CTS/RTS\n"),
    1051: dump(1051, "FTX-1", "Yaesu", "RS-232", "Serial speed: 4800..115200 baud, 8N1, ctrl=NONE\n", "Beta"),
    2031: dump(2031, "TS-590S", "Kenwood", "RS-232", "Serial speed: 4800..115200 baud, 8N1, ctrl=CTS/RTS\n"),
}
SOURCES = {
    "hamlib-4.7.2/rigs/dummy/dummy.c": "struct rig_caps dummy_caps =\n{\n    RIG_MODEL(RIG_MODEL_DUMMY),\n    .ptt_type =       RIG_PTT_RIG,\n};\n"
    "struct rig_caps netrigctl_caps =\n{\n    RIG_MODEL(RIG_MODEL_NETRIGCTL),\n    .ptt_type = RIG_PTT_RIG_MICDATA,\n};\n",
    "hamlib-4.7.2/rigs/yaesu/ftdx101.c": "struct rig_caps ftdx101d_caps =\n{\n    RIG_MODEL(RIG_MODEL_FTDX101D),\n    .ptt_type =           RIG_PTT_RIG,\n};\n",
    "hamlib-4.7.2/rigs/yaesu/ftx1/ftx1.c": "struct rig_caps ftx1_caps =\n{\n    RIG_MODEL(RIG_MODEL_FTX1),\n    .ptt_type = RIG_PTT_RIG,\n};\n",
    "hamlib-4.7.2/rigs/kenwood/ts590.c": "struct rig_caps ts590_caps =\n{\n    RIG_MODEL(RIG_MODEL_TS590S),\n    .ptt_type = RIG_PTT_RIG_MICDATA,\n};\n",
}


@pytest.fixture(scope="module")
def gen() -> ModuleType:
    loader = importlib.machinery.SourceFileLoader("gen_rigmodels", str(SCRIPT))
    spec = importlib.util.spec_from_loader("gen_rigmodels", loader)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


def fake_run(dumps: dict[int, str] = DUMPS, listing: str = LISTING, version: str = VERSION_LINE):  # type: ignore[no-untyped-def]
    def run(argv: list[str]) -> str:
        assert "-r" not in argv and "-p" not in argv and "-P" not in argv and not any("/dev/" in a for a in argv)
        if argv[1:] == ["--version"]:
            return version
        if argv[1:] == ["-l"]:
            return listing
        assert argv[1] == "-m" and argv[3:] == ["-u"], argv
        return dumps[int(argv[2])]

    return run


def test_the_ids_are_the_first_word_of_each_line_of_the_list_and_a_do_not_use_line_fails(gen: ModuleType) -> None:
    assert gen.model_ids(LISTING) == [
        (1, "RIG_MODEL_DUMMY"),
        (2, "RIG_MODEL_NETRIGCTL"),
        (1040, "RIG_MODEL_FTDX101D"),
        (1051, "RIG_MODEL_FTX1"),
        (2031, "RIG_MODEL_TS590S"),
    ]
    with pytest.raises(gen.GenError, match="ended its list early"):
        gen.model_ids(LISTING + "Do not use Misc as mfg_name\n")
    with pytest.raises(gen.GenError):
        gen.model_ids(LISTING.splitlines()[0] + "\n")


def test_a_serial_model_that_sets_and_reads_the_frequency_is_kept_with_its_speeds_and_handshake(
    gen: ModuleType,
) -> None:
    assert gen.record_of(1040, DUMPS[1040], "RIG_PTT_RIG") == {
        "id": 1040,
        "maker": "Yaesu",
        "name": "FTDX-101D",
        "status": "Stable",
        "speeds": [4800, 38400],
        "handshake": "hardware",
        "ptt_data": False,
        "ptt": True,
    }
    record = gen.record_of(2031, DUMPS[2031], "RIG_PTT_RIG_MICDATA")
    assert record["ptt_data"] is True and record["ptt"] is True
    assert gen.record_of(1051, DUMPS[1051], "RIG_PTT_RIG")["handshake"] == "none"
    xonxoff = DUMPS[1051].replace("ctrl=NONE", "ctrl=XONXOFF")
    assert gen.record_of(1051, xonxoff, "RIG_PTT_RIG")["handshake"] == "xonxoff"


def test_a_model_keyed_by_nothing_of_its_own_keeps_its_place_without_the_keying(gen: ModuleType) -> None:
    for ptt_type, can in (("RIG_PTT_NONE", "Y"), ("RIG_PTT_SERIAL_DTR", "Y"), ("RIG_PTT_RIG", "N")):
        text = DUMPS[1040].replace("Can set PTT:\tY", f"Can set PTT:\t{can}")
        record = gen.record_of(1040, text, ptt_type)
        assert record is not None and record["ptt"] is False and record["ptt_data"] is False


def test_network_usb_and_buggy_models_and_those_that_cannot_set_or_read_the_frequency_are_left_out(
    gen: ModuleType,
) -> None:
    assert gen.record_of(2, DUMPS[2], "RIG_PTT_RIG") is None
    for port in ("USB", "UDP Network link", "Device driver", "Parallel", "None"):
        assert (
            gen.record_of(1040, DUMPS[1040].replace("Port type:\tRS-232", f"Port type:\t{port}"), "RIG_PTT_RIG") is None
        )
    assert gen.record_of(1040, DUMPS[1040].replace("Stable", "Buggy"), "RIG_PTT_RIG") is None
    for line in ("Can set Frequency:\tY", "Can get Frequency:\tY"):
        assert gen.record_of(1040, DUMPS[1040].replace(line, line.replace("Y", "N")), "RIG_PTT_RIG") is None
    dummy = gen.record_of(1, DUMPS[1], "RIG_PTT_RIG")
    assert dummy is not None and dummy["name"] == "Dummy" and dummy["speeds"] == [0, 0]


def test_a_dump_of_another_model_or_without_its_lines_fails(gen: ModuleType) -> None:
    for wrong in (
        DUMPS[1051],
        DUMPS[1040].replace("Serial speed: 4800..38400 baud, 8N2, ctrl=CTS/RTS\n", ""),
        DUMPS[1040].replace("Backend status:\tStable", "Backend status:\tNew"),
        DUMPS[1040].replace("Mfg name:\tYaesu\n", ""),
    ):
        with pytest.raises(gen.GenError):
            gen.record_of(1040, wrong, "RIG_PTT_RIG")


def test_the_ptt_type_comes_from_the_caps_of_the_source_since_the_dump_says_none_for_every_model(
    gen: ModuleType,
) -> None:
    assert gen.ptt_types(SOURCES) == {
        "RIG_MODEL_DUMMY": "RIG_PTT_RIG",
        "RIG_MODEL_NETRIGCTL": "RIG_PTT_RIG_MICDATA",
        "RIG_MODEL_FTDX101D": "RIG_PTT_RIG",
        "RIG_MODEL_FTX1": "RIG_PTT_RIG",
        "RIG_MODEL_TS590S": "RIG_PTT_RIG_MICDATA",
    }
    plain = "struct rig_caps x_caps =\n{\n    RIG_MODEL(RIG_MODEL_X),\n};\n"
    assert gen.ptt_types({"a.c": plain}) == {"RIG_MODEL_X": "RIG_PTT_NONE"}
    same = plain.replace("),\n", "),\n    .ptt_type = RIG_PTT_RIG,\n")
    assert gen.ptt_types({"a.c": same, "b.c": same}) == {"RIG_MODEL_X": "RIG_PTT_RIG"}
    with pytest.raises(gen.GenError, match="has the PTT types"):
        gen.ptt_types({"a.c": plain, "b.c": same})
    with pytest.raises(gen.GenError):
        gen.ptt_types({"a.c": plain.replace("RIG_MODEL(RIG_MODEL_X),", "")})
    with pytest.raises(gen.GenError):
        gen.ptt_types({"a.c": same.replace("RIG_PTT_RIG", "MY_PTT")})


def test_the_sources_are_read_out_of_the_pinned_archive_and_another_archive_is_refused(
    gen: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    archive = tmp_path / "hamlib.tar.gz"
    with tarfile.open(archive, "w:gz") as tar:
        for name, text in {**SOURCES, "hamlib-4.7.2/src/rig.c": "struct rig_caps no;"}.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            tar.addfile(info, io.BytesIO(text.encode()))
    with pytest.raises(gen.GenError, match="pinned SHA-256"):
        gen.sources_of(archive)
    monkeypatch.setattr(gen.hamlib, "SOURCE_SHA256", gen.buildtool.sha256(archive))
    assert gen.sources_of(archive) == SOURCES


def test_the_file_is_the_version_then_the_kept_models_by_id_one_a_line(gen: ModuleType) -> None:
    text = gen.generate(["rigctld"], fake_run(), SOURCES)
    data = json.loads(text)
    assert data["hamlib"] == hamlib.VERSION
    assert [m["id"] for m in data["models"]] == [1, 1040, 1051, 2031]
    assert text.splitlines()[3].startswith('    {"id": 1, ') and len(text.splitlines()) == 3 + 4 + 2
    with pytest.raises(gen.GenError, match="the pin is"):
        gen.generate(["rigctld"], fake_run(version=VERSION_LINE.replace("4.7.2", "4.7.1")), SOURCES)
    with pytest.raises(gen.GenError, match="no rig_caps"):
        gen.generate(["rigctld"], fake_run(), {k: v for k, v in SOURCES.items() if "ts590" not in k})


def test_check_says_whether_the_file_is_what_the_build_says_and_writes_nothing(
    gen: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "neoaprs" / "rigmodels.json"
    target.parent.mkdir()
    made = gen.generate(["rigctld"], fake_run(), SOURCES)
    monkeypatch.setattr(gen, "ROOT", tmp_path)
    monkeypatch.setattr(gen.hamlib, "MODELS_FILE", target)
    monkeypatch.setattr(gen, "sources_of", lambda archive: SOURCES)
    monkeypatch.setattr(gen, "run_program", fake_run())
    args = ["--program", "rigctld", "--source", str(tmp_path / "unused.tar.gz")]
    assert gen.main([*args, "--check"]) == 1 and not target.exists()
    assert gen.main(args) == 0 and target.read_text(encoding="utf-8") == made
    assert gen.main([*args, "--check"]) == 0
    target.write_text(made.replace("FTX-1", "FTX-2"), encoding="utf-8")
    assert gen.main([*args, "--check"]) == 1
    assert "is not what the build says" in capsys.readouterr().err


def test_the_committed_file_is_of_the_pinned_version_and_holds_the_named_radios() -> None:
    data = json.loads(hamlib.MODELS_FILE.read_text(encoding="utf-8"))
    assert data["hamlib"] == hamlib.VERSION
    ids = [m["id"] for m in data["models"]]
    assert ids == sorted(set(ids)) and ids[0] == hamlib.DUMMY
    names = {m["id"]: (m["maker"], m["name"]) for m in data["models"]}
    for model_id, name in {
        1035: "FT-991",
        1036: "FT-891",
        1040: "FTDX-101D",
        1042: "FTDX-10",
        1044: "FTDX-101MP",
        1049: "FT-710",
        1051: "FTX-1",
    }.items():
        assert names[model_id] == ("Yaesu", name)
    for model_id, name in {3073: "IC-7300", 3078: "IC-7610", 3081: "IC-9700", 3085: "IC-705"}.items():
        assert names[model_id] == ("Icom", name)
    for model_id, name in {2031: "TS-590S", 2037: "TS-590SG", 2041: "TS-890S"}.items():
        assert names[model_id] == ("Kenwood", name)
    models = hamlib.models()
    assert models[2031].ptt_data and models[2037].ptt_data and not models[1040].ptt_data
    assert not {2, 4} & set(models), "the software back-ends (NET rigctl, FLRig) are not radios"
    assert all(m.maker != "Hamlib" for i, m in models.items() if i != hamlib.DUMMY)
