"""A radio's control in its settings (contract 7.1, 4.1): `rig` names none, a model NeoAPRS runs rigctld for,
or the operator's rigctld or flrig; `rig_port` and `rig_speed` go with a model; the keying by the control
goes with a control that keys that way; a CAT port is one radio's; `dial` is a whole number of hertz."""

import asyncio
import socket
from collections.abc import Mapping

import pytest

from neoaprs import radioedits
from neoaprs.claims import Claim, Claims
from neoaprs.coded import CodedError
from neoaprs.config import DEFAULTS, Config, SettingError
from neoaprs.radiohealth import devices
from neoaprs.radiospec import RadioError, RadioSpec
from neoaprs.radiotypes import BY_KEY, kind_field
from neoaprs.rigchecks import settled
from neoaprs.rigcontrol import RigSpec, control_claim, program_addresses, spec_of
from neoaprs.rigmodels import models
from neoaprs.rigsetting import program_host, restart_values, rig_claim, rig_of
from neoaprs.serialprobe import named_ports, port_key
from neoaprs.web.confighandlers import refuse_held
from neoaprs.web.views import config_values
from tests.support.fakedriver import spec, with_radios

FTDX101D, TS590SG, FT757GX, FTX1 = 1040, 2037, 1006, 1051


def mercury(id: int = 2, **settings: str) -> RadioSpec:
    return spec(id, "hf", type="mercury", **settings)


def station(*radios: RadioSpec) -> Config:
    return with_radios(DEFAULTS, radios)


def saved(radio: RadioSpec, **values: str) -> Mapping[str, str]:
    """The radio's settings after the page stores these values in one save."""
    return radioedits.with_settings(station(radio), radio.id, values).settings


def refused(radio: RadioSpec, **values: str) -> RadioError:
    with pytest.raises(RadioError) as found:
        radioedits.with_settings(station(radio), radio.id, values)
    return found.value


def parse(key: str, text: str) -> str:
    return Config.check_radio(mercury(), key, text)


# ---- the fields of the types


def test_radio_control_is_offered_on_the_mercury_and_sound_card_types_and_the_dial_on_those_with_a_mark() -> None:
    controlled = {key for key, t in BY_KEY.items() if t.can.rig_control}
    dialled = {key for key, t in BY_KEY.items() if t.can.dial}
    assert controlled == {"mercury", "mercury-own", "direwolf", "direwolf-300"}
    assert dialled == {"mercury", "mercury-own", "direwolf-300", "dummy-hf"}, (
        "the Packet radio on a sound card keys and fills {freq} by its control but has no menu of frequencies"
    )
    for key, t in BY_KEY.items():
        keys = [f.key for f in t.fields]
        assert ({"rig", "rig_port", "rig_speed"} <= set(keys)) == (key in controlled)
        assert ("dial" in keys) == (key in dialled) and "psk_dial" not in keys
    assert [f.key for f in BY_KEY["mercury"].fields][:5] == ["sound_card", "rig", "rig_port", "rig_speed", "keying"], (
        "Radio control after the sound card, before the keying"
    )


# ---- each setting on its own


def test_the_control_is_none_a_model_of_the_list_or_the_operators_rigctld_or_flrig_at_an_address() -> None:
    assert [parse("rig", text) for text in ("", " HAMLIB: 1040 ", "rigctld", " FLRIG ")] == [
        "",
        "hamlib:1040",
        "rigctld",
        "flrig",
    ]
    assert parse("rig", "rigctld:192.168.1.5:4533") == "rigctld:192.168.1.5:4533"
    assert parse("rig", "flrig:[::1]:12345") == "flrig:[::1]:12345"
    for wrong in ("hamlib:999999", "hamlib:", "hamlib:abc", "hamlib", "ft-991", "rig", "rigctld:a b:1"):
        with pytest.raises(RadioError) as found:
            parse("rig", wrong)
        assert found.value.code == "setting.rig_model", wrong
    for wrong in ("rigctld:host:0", "flrig:localhost", "rigctld:h:65536"):
        with pytest.raises(RadioError) as found:
            parse("rig", wrong)
        assert found.value.code == "setting.not_hostport", wrong


def test_a_program_of_the_operator_without_an_address_is_this_computer_on_its_usual_port() -> None:
    assert rig_of("rigctld").host_port == ("127.0.0.1", 4532) and rig_of("flrig").host_port == ("127.0.0.1", 12345)
    assert rig_of("hamlib:1040").rig_model == models()[FTDX101D] and rig_of("").kind == ""
    assert rig_of("rigctld:Shack.local:4533").claim == "rig shack.local:4533"
    assert rig_claim("rigctld") == rig_claim("rigctld:127.0.0.1:4532") == "rig loopback:4532"
    assert rig_claim("hamlib:1040") == rig_claim("") == rig_claim("nonsense") == ""


def test_a_program_on_the_loopback_is_one_claim_by_any_name_or_address_of_it() -> None:
    loopback = [
        ("localhost", ()),
        ("LocalHost.", ()),
        ("rig.localhost", ()),
        ("127.0.0.1", ()),
        ("127.0.1.1", ()),
        ("::1", ()),
        ("mypc", ("127.0.1.1",)),
        ("mypc", ("::1", "127.0.0.1")),
    ]
    for host, addresses in loopback:
        assert program_host(host, addresses) == "loopback", host
    assert program_host("RigPC", ("192.168.1.5",)) == "rigpc"
    assert program_host("mixed", ("127.0.0.1", "192.168.1.5")) == "mixed"
    assert program_host("FE80::1%eth0") == "fe80::1%eth0" and program_host("rig.local") == "rig.local", "none looked up"
    assert rig_claim("rigctld:localhost:4532") == rig_claim("rigctld:[::1]:4532") == "rig loopback:4532"
    mypc = RigSpec(3, "rigctld", host="mypc", port=4532)
    assert control_claim(mypc, ("127.0.1.1",)) == Claim("serial", "rig loopback:4532", 3)
    assert control_claim(mypc) == Claim("serial", "rig mypc:4532", 3)


async def test_the_addresses_of_a_programs_name_are_looked_up_for_its_claim_and_none_for_an_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert await program_addresses(RigSpec(3, "rigctld", host="127.0.0.1", port=4532)) == ()
    assert await program_addresses(RigSpec(3, "rigctld", host="localhost", port=4532)) == ()
    assert await program_addresses(RigSpec(3, "hamlib", model=FTDX101D, cat_port="/dev/ttyUSB0")) == ()
    seen: list[str] = []

    async def found(host: str, port: int, **kwargs: object) -> list[object]:
        seen.append(host)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.1.1", port))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", found)
    assert await program_addresses(RigSpec(3, "flrig", host="mypc", port=12345)) == ("127.0.1.1",) and seen == ["mypc"]

    async def fails(host: str, port: int, **kwargs: object) -> list[object]:
        raise socket.gaierror(socket.EAI_NONAME, "Name or service not known")

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", fails)
    assert await program_addresses(RigSpec(3, "rigctld", host="rigpc", port=4532)) == (), "claimed by its name"


def test_a_speed_is_empty_or_a_standard_rate_and_a_dial_a_whole_number_of_hertz() -> None:
    assert parse("rig_speed", "") == "" and parse("rig_speed", " 38400 ") == "38400"
    for wrong in ("38401", "fast", "-9600", "0"):
        with pytest.raises(RadioError) as found:
            parse("rig_speed", wrong)
        assert found.value.code == "setting.rig_speed", wrong
    assert parse("dial", "") == "" and parse("dial", "14107000") == "14107000"
    assert parse("dial", "999999999999") == "999999999999" and parse("dial", "1") == "1", (
        "no frequency is judged: the bounds are the number's"
    )
    for wrong, code in (("0", "setting.range"), ("1000000000000", "setting.range"), ("14.107", "setting.not_whole")):
        with pytest.raises(RadioError) as found:
            parse("dial", wrong)
        assert found.value.code == code, wrong


def test_the_keying_by_the_control_is_rig_or_a_line_of_the_cat_port_and_a_program_is_no_keying_any_more() -> None:
    assert [parse("keying", k) for k in ("rig", "rig:rts", "rig:dtr", "vox")] == ["rig", "rig:rts", "rig:dtr", "vox"]
    for program in ("flrig", "rigctld:127.0.0.1:4532"):
        with pytest.raises(RadioError) as found:
            parse("keying", program)
        assert found.value.code == "setting.not_keying"


# ---- the rules between them (4.1)


def test_a_cat_port_and_a_speed_go_with_a_model_and_a_speed_with_the_models_range() -> None:
    assert saved(mercury(), rig="hamlib:1040", rig_port="/dev/ttyUSB0", rig_speed="38400")["rig_speed"] == "38400"
    assert refused(mercury(), rig_port="/dev/ttyUSB0").code == "setting.rig_port_without_model"
    assert refused(mercury(rig="rigctld"), rig_port="/dev/ttyUSB0").code == "setting.rig_port_without_model"
    assert refused(mercury(), rig_speed="9600").code == "setting.rig_speed"
    assert not models()[FTDX101D].takes(1200) and not models()[FTDX101D].takes(115200)
    assert refused(mercury(rig="hamlib:1040"), rig_speed="115200").code == "setting.rig_speed"
    assert saved(mercury(), rig="hamlib:1040", rig_port="")["rig_port"] == "", "an empty CAT port is no claim"


def test_a_change_of_the_control_keeps_the_cat_port_and_clears_a_speed_the_new_control_does_not_take() -> None:
    radio = mercury(rig="hamlib:1040", rig_port="/dev/ttyUSB0", rig_speed="38400")
    after = saved(radio, rig="")
    assert (after["rig"], after["rig_port"], after["rig_speed"]) == ("", "/dev/ttyUSB0", "")
    assert saved(radio, rig="hamlib:2037")["rig_speed"] == "38400", "the TS-590SG takes 38400 too"


def test_keying_by_the_control_needs_a_control_that_keys_that_way() -> None:
    model = mercury(rig="hamlib:1051", rig_port="/dev/ttyUSB0")
    assert [saved(model, keying=k)["keying"] for k in ("rig", "rig:rts", "rig:dtr")] == ["rig", "rig:rts", "rig:dtr"]
    assert saved(mercury(rig="flrig"), keying="rig")["keying"] == "rig", "the operator's program keys by its commands"
    assert refused(mercury(), keying="rig").code == "setting.keying_needs_control"
    assert refused(mercury(rig="rigctld"), keying="rig:rts").code == "setting.keying_needs_control", (
        "the CAT port of the operator's rigctld is his program's, not NeoAPRS's"
    )
    assert not models()[FT757GX].ptt and models()[FTDX101D].handshake == "hardware"
    assert refused(mercury(rig="hamlib:1006"), keying="rig").code == "setting.keying_model_no_ptt"
    assert saved(mercury(rig="hamlib:1006", rig_port="/dev/ttyUSB0"), keying="rig:rts")["keying"] == "rig:rts", (
        "a model that cannot key by its commands is keyed by a line of its CAT port"
    )
    assert refused(mercury(rig="hamlib:1040"), keying="rig:rts").code == "setting.keying_on_handshake"
    assert saved(mercury(rig="hamlib:1040"), keying="rig:dtr")["keying"] == "rig:dtr"


def test_a_change_of_the_control_clears_a_keying_by_it_that_no_longer_fits() -> None:
    assert saved(mercury(rig="hamlib:1051", keying="rig:rts"), rig="")["keying"] == ""
    assert saved(mercury(rig="hamlib:1051", keying="rig:rts"), rig="rigctld")["keying"] == ""
    assert saved(mercury(rig="rigctld", keying="rig"), rig="flrig")["keying"] == "rig"
    assert saved(mercury(rig="hamlib:1051", keying="rig"), rig="hamlib:1006")["keying"] == ""
    assert saved(mercury(rig="hamlib:1051", keying="rig:rts"), rig="hamlib:1040")["keying"] == ""
    assert saved(mercury(rig="hamlib:1051", keying="rts:/dev/ttyUSB1"), rig="")["keying"] == "rts:/dev/ttyUSB1"


def test_a_keying_line_is_never_on_the_radios_own_cat_port() -> None:
    radio = mercury(rig="hamlib:1040", rig_port="/dev/ttyUSB0")
    assert refused(radio, keying="rts:/dev/ttyUSB0").code == "setting.keying_on_cat_port"
    assert refused(radio, keying="dtr: /dev/ttyUSB0").code == "setting.keying_on_cat_port"
    assert saved(radio, keying="rts:/dev/ttyUSB1")["keying"] == "rts:/dev/ttyUSB1", "the FTDX101's second port"
    with pytest.raises(RadioError) as found:
        radioedits.with_settings(
            station(mercury(keying="rts:/dev/ttyUSB1")), 2, {"rig": "hamlib:1040", "rig_port": "/dev/ttyUSB1"}
        )
    assert found.value.code == "setting.keying_on_cat_port"
    assert saved(mercury(rig="rigctld", rig_port="/dev/ttyUSB1"), keying="rts:/dev/ttyUSB1")["keying"], (
        "a CAT port stored beside the operator's own rigctld is no CAT port of NeoAPRS"
    )


def test_the_rules_compare_names_of_one_device_by_the_comparison_given() -> None:
    before = mercury(rig="hamlib:1040", rig_port="/dev/serial/by-id/usb-Silicon_Labs-if00")
    after = mercury(rig="hamlib:1040", rig_port=before.settings["rig_port"], keying="rts:/dev/ttyUSB0")
    assert settled(before, after) is after, "by text the two names are two devices"
    with pytest.raises(SettingError) as found:
        settled(before, after, lambda a, b: True)
    assert found.value.key == "radio/2/keying" and found.value.code == "setting.keying_on_cat_port"


# ---- the claims


def test_the_cat_port_is_a_serial_claim_only_while_a_model_is_the_control() -> None:
    model = mercury(rig="hamlib:1040", rig_port="/dev/ttyUSB0", keying="rts:/dev/ttyUSB1")
    assert devices(model) == [
        ("rig_port", "serial", port_key("/dev/ttyUSB0")),
        ("keying", "keying", port_key("/dev/ttyUSB1")),
    ]
    assert devices(mercury(rig="", rig_port="/dev/ttyUSB0")) == []
    assert devices(mercury(rig="flrig:10.0.0.2:12345", rig_port="/dev/ttyUSB0", keying="rig")) == [
        ("rig", "keying", "rig 10.0.0.2:12345")
    ]
    config = station(model, mercury(3, rig="rigctld", rig_port="/dev/ttyUSB5"))
    assert set(named_ports(config)) == {
        Claim("serial", port_key("/dev/ttyUSB0"), 2),
        Claim("keying", port_key("/dev/ttyUSB1"), 2),
    }, "the operator's program is no device of the search"


def held(before: Config, after: Config, claims: Claims | None = None) -> SettingError:
    with pytest.raises(SettingError) as found:
        refuse_held(before, after, claims or Claims())
    return found.value


def test_two_radios_never_claim_one_cat_port_or_one_rigctld_or_flrig() -> None:
    first = mercury(2, rig="hamlib:1040", rig_port="/dev/ttyUSB0")
    base = station(first, spec(3, "fm", type="direwolf"))
    one_port = station(first, spec(3, "fm", type="direwolf", rig="hamlib:3073", rig_port="/dev/ttyUSB0"))
    assert (refusal := held(base, one_port)).key == "radio/3/rig_port" and refusal.code == "radio.resource_held"
    keyed_on_it = station(first, spec(3, "fm", type="direwolf", keying="rts:/dev/ttyUSB0"))
    assert held(base, keyed_on_it).key == "radio/3/keying", "a keying line on another radio's CAT port"
    one_program = station(mercury(2, rig="rigctld"), spec(3, "fm", type="direwolf", rig="rigctld:127.0.0.1:4532"))
    assert held(station(mercury(2, rig="rigctld"), spec(3, "fm", type="direwolf")), one_program).key == "radio/3/rig"
    other = station(mercury(2, rig="rigctld"), spec(3, "fm", type="direwolf", rig="rigctld:127.0.0.1:4533"))
    refuse_held(station(mercury(2, rig="rigctld"), spec(3, "fm", type="direwolf")), other, Claims())
    unused = station(mercury(2, rig="", rig_port="/dev/ttyUSB0"), spec(3, "fm", type="direwolf"))
    takes_it = spec(3, "fm", type="direwolf", rig="hamlib:3073", rig_port="/dev/ttyUSB0")
    refuse_held(unused, station(unused.radios[0], takes_it), Claims())  # a CAT port kept without a model claims nothing
    claims = Claims()
    assert claims.hold(Claim("serial", port_key("/dev/ttyUSB7"), 4)) is None
    taken = station(first, spec(3, "fm", type="direwolf", rig="hamlib:3073", rig_port="/dev/ttyUSB7"))
    assert held(base, taken, claims).params["held_by"] == 0, "a port that some other holder holds"


# ---- the restart rules (7.2), the modem's keying, the no-devices switch


def test_the_control_restarts_the_radio_and_the_dial_does_not() -> None:
    radio = mercury(rig="hamlib:1040", rig_port="/dev/ttyUSB0", rig_speed="38400", dial="14107000")
    assert restart_values(radio.settings) == ("hamlib:1040", "/dev/ttyUSB0", "38400")
    for key, value in (("rig", "hamlib:1044"), ("rig_port", "/dev/ttyUSB3"), ("rig_speed", "9600")):
        assert restart_values({**radio.settings, key: value}) != restart_values(radio.settings), key
    assert restart_values({**radio.settings, "dial": "7054100"}) == restart_values(radio.settings)


def test_a_modem_keyed_by_the_radios_control_keys_nothing_itself() -> None:
    from neoaprs import direwolf, mercury as modem

    for text in ("rig", "rig:rts", "rig:dtr"):
        keying = modem.keying_of(text)
        assert keying.by_control and not keying.rig and direwolf.ptt_line(keying) == ""
        assert modem.command(["mercury"], "m.ini", "", keying)[-2:] == ["-P", "none"]


def test_the_kind_of_a_radio_may_store_its_types_control_settings() -> None:
    assert kind_field("hf", "rig") is not None and kind_field("fm", "rig_port") is not None
    assert kind_field("lora", "rig") is None and kind_field("fm", "dial") is not None
    with pytest.raises(CodedError):
        rig_of("hamlib:0")


def test_a_cat_port_is_the_name_of_a_serial_device_and_never_an_address() -> None:
    for port in (
        "/dev/ttyUSB0",
        "/dev/serial/by-path/pci-0000:00:14.0-usb-0:1:1.0-port0",
        "COM3",
        "com12",
        "\\\\.\\COM10",
    ):
        assert saved(mercury(), rig="hamlib:1040", rig_port=port)["rig_port"] == port
    for port in (
        "socket://10.0.0.5:4532",
        "tcp://radio.lan:4532",
        "bt://00:11:22:33:44:55",
        "rfc2217://10.0.0.5:4000",
        "computer.lan:4532",
        "COM",
        "COM0",
        "com3x",
        "radio.local",
        "/home/me/tty",
    ):
        error = refused(mercury(rig="hamlib:1040"), rig_port=port)
        assert (error.code, error.params["value"]) == ("setting.not_serial_port", port), port


def test_hamlibs_dummy_is_no_model_a_station_can_have() -> None:
    with pytest.raises(RadioError) as found:
        parse("rig", "hamlib:1")
    assert found.value.code == "setting.rig_model"


def test_a_model_the_carried_hamlib_no_longer_has_reads_as_no_control_and_the_other_saves_still_go() -> None:
    gone = mercury(rig="hamlib:999999", rig_port="/dev/ttyUSB0", keying="rig")
    config = station(gone)
    assert config_values(config, [])["radio_values"]["radio/2/rig"] == "", "the list with nothing chosen"
    assert spec_of(gone) is None, "no control runs, and the keying by it has none: its frames wait"
    assert saved(gone, sound_card="plughw:1,0")["sound_card"] == "plughw:1,0"
    assert saved(gone, keying="vox")["keying"] == "vox"
    assert saved(gone, rig="hamlib:1040")["rig"] == "hamlib:1040"


def test_an_address_typed_for_the_operators_program_is_stored_as_typed() -> None:
    for typed in ("rigctld:127.0.0.1:4532", "rigctld:[::1]:4532", "flrig:127.0.0.1:12346", "rigctld:localhost:4532"):
        assert saved(mercury(), rig=typed)["rig"] == typed
