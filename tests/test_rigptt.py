"""The clients of flrig and rigctld (neoaprs/rigptt.py) against stand-ins that answer in pieces, slowly,
with garbage, with too much, or reset the connection: every failure is a RigRefused, never another error."""

import asyncio
import logging
import socket
from typing import Any

import pytest

from neoaprs import mercury, rigconnect
from neoaprs.rigptt import Flrig, Rigctld, RigRefused, ptt_for
from tests.support.env import until
from tests.support.fakerig import FakeFlrig, FakeRig, FakeRigctld

ANSWER_SEC = 0.5
FAKES = pytest.mark.parametrize("fake_kind", [FakeFlrig, FakeRigctld], ids=["flrig", "rigctld"])


def client(fake: FakeRig, host: str = "127.0.0.1") -> Flrig | Rigctld:
    return (Flrig if isinstance(fake, FakeFlrig) else Rigctld)(host, fake.port, ANSWER_SEC)


@FAKES
async def test_an_answer_split_across_packets_is_read_whole(fake_kind: type) -> None:
    fake = await fake_kind(mode="split").start()
    await client(fake).set(True)
    assert fake.ptt == 1
    await client(fake).set(False)
    await client(fake).probe()
    assert fake.ptt == 0


@FAKES
async def test_a_slow_answer_within_the_limit_is_waited_for(fake_kind: type) -> None:
    fake = await fake_kind(gate=asyncio.Event()).start()
    setting = asyncio.ensure_future(client(fake).set(True))
    await until(lambda: fake.asked)
    assert not setting.done()
    assert fake.gate is not None
    fake.gate.set()
    await setting
    assert fake.ptt == 1


@FAKES
@pytest.mark.parametrize("mode", ["garbage", "huge", "reset"])
async def test_an_answer_that_cannot_be_read_is_a_refusal_that_may_have_keyed(fake_kind: type, mode: str) -> None:
    fake = await fake_kind(mode=mode).start()
    with pytest.raises(RigRefused) as e:
        await client(fake).set(True)
    assert fake.ptt == 1 and not e.value.answered, "the program took the key-down: the rig may be keyed"
    with pytest.raises(RigRefused):
        await client(fake).probe()


async def test_a_rigctld_error_answer_to_a_key_down_may_have_keyed_the_rig() -> None:
    fake = await FakeRigctld(mode="error").start()
    with pytest.raises(RigRefused, match="RPRT -5") as e:
        await client(fake).set(True)
    assert fake.ptt == 1 and not e.value.answered


async def test_a_rig_that_cannot_read_its_ptt_is_believed_on_the_answer_to_its_set() -> None:
    fake = await FakeRigctld(mode="unreadable").start()
    rig = client(fake)
    await rig.set(True)
    assert fake.ptt == 1
    await rig.set(False)
    await rig.probe()
    assert fake.ptt == 0 and fake.asked.count("t") == 3
    fake.mode = "refuse"
    with pytest.raises(RigRefused, match="RPRT -1"):
        await rig.set(False)


async def test_a_host_label_over_63_characters_is_a_refusal(monkeypatch: pytest.MonkeyPatch) -> None:
    async def lookup(host: str, *args: Any, **kwargs: Any) -> list[Any]:
        host.encode("idna")  # what socket.getaddrinfo does first: UnicodeError for a label over 63
        return []

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    with pytest.raises(RigRefused, match="rigctld at .*label too long"):
        await Rigctld("a" * 70 + ".x", 4532, ANSWER_SEC).probe()
    with pytest.raises(RigRefused, match="flrig at .*label too long"):
        await Flrig("a" * 70 + ".x", 12345, ANSWER_SEC).set(False)


@pytest.mark.skipif(not socket.has_ipv6, reason="no IPv6 on this system")
@FAKES
async def test_an_ipv6_literal_is_connected_to_and_named_in_brackets(fake_kind: type) -> None:
    try:
        fake = await fake_kind(host="::1").start()
    except OSError:
        pytest.skip("no IPv6 loopback")
    keying = mercury.keying_of(f"{'flrig' if fake_kind is FakeFlrig else 'rigctld'}:[::1]:{fake.port}")
    rig = ptt_for(keying.kind, *keying.address)
    await rig.set(True)
    assert fake.ptt == 1 and rig.describe().endswith(f"at [::1]:{fake.port}")
    assert all(f"Host: [::1]:{fake.port}\r\n" in head for head in fake.heads)


@FAKES
async def test_a_host_name_is_looked_up_and_connected_to(fake_kind: type) -> None:
    fake = await fake_kind().start()
    await client(fake, "localhost").set(True)
    assert fake.ptt == 1


@FAKES
async def test_a_name_whose_first_address_holds_its_connect_is_reached_at_the_next_and_that_one_first_after(
    fake_kind: type, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # Windows gives localhost's ::1 first and refuses a closed port of its loopback only after 2 s
    fake = await fake_kind().start()
    real, tried, held = asyncio.open_connection, [], []

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        return [
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("::1", port, 0, 0)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port)),
        ]

    async def connect(address: str, port: int, **kwargs: Any) -> Any:
        tried.append(address)
        if address == "::1":
            try:
                await asyncio.sleep(2.0)
            finally:
                held.append(address)
            raise ConnectionRefusedError()
        return await real(address, port, **kwargs)

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    monkeypatch.setattr(asyncio, "open_connection", connect)
    rig = client(fake, "localhost")
    await rig.set(True)
    assert fake.ptt == 1 and tried[:2] == ["::1", "127.0.0.1"]
    await until(lambda: held == ["::1"])
    await rig.set(False)
    await rig.probe()
    assert fake.ptt == 0 and tried.count("::1") == 1 and set(tried[1:]) == {"127.0.0.1"}
    assert [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING] == []


def two_addresses(monkeypatch: pytest.MonkeyPatch, connect: Any) -> None:
    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.2", port)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.3", port)),
        ]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    monkeypatch.setattr(asyncio, "open_connection", connect)


async def test_an_address_that_worked_and_then_refuses_is_passed_over_for_the_others(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = await FakeRigctld().start()
    real, listening = asyncio.open_connection, {"127.0.0.3"}

    async def connect(address: str, port: int, **kwargs: Any) -> Any:
        if address not in listening:
            raise ConnectionRefusedError()
        return await real("127.0.0.1", port, **kwargs)

    two_addresses(monkeypatch, connect)
    rig = Rigctld("rig.localhost", fake.port, ANSWER_SEC)
    await rig.set(True)
    listening = {"127.0.0.2"}
    await rig.set(False)
    assert fake.ptt == 0


async def test_of_two_addresses_that_connect_at_once_one_is_asked_and_the_other_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = await FakeRigctld().start()
    made = {a: await asyncio.open_connection("127.0.0.1", fake.port) for a in ("127.0.0.2", "127.0.0.3")}
    second = asyncio.Event()

    async def connect(address: str, port: int, **kwargs: Any) -> Any:
        if address == "127.0.0.2":
            await second.wait()
        second.set()
        return made[address]

    two_addresses(monkeypatch, connect)
    await Rigctld("rig.localhost", fake.port, ANSWER_SEC).set(True)
    assert fake.ptt == 1 and fake.asked == ["T 1", "t"]
    await until(lambda: all(writer.transport.is_closing() for _, writer in made.values()))


@FAKES
async def test_the_answer_has_its_whole_limit_from_the_connection_whatever_the_lookup_took(
    fake_kind: type, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = await fake_kind(gate=asyncio.Event()).start()

    async def slow_lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        await asyncio.sleep(0.7)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", slow_lookup)
    probing = asyncio.ensure_future(
        (Flrig if fake_kind is FakeFlrig else Rigctld)("rig.localhost", fake.port, 1.0).probe()
    )
    await until(lambda: fake.asked)
    await asyncio.sleep(0.5)
    assert fake.gate is not None
    fake.gate.set()
    await probing


async def test_a_host_name_whose_lookup_hangs_is_looked_up_once_whatever_the_attempts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop = asyncio.get_running_loop()
    lookups: list[str] = []
    answer = asyncio.Event()

    async def hanging(host: str, *args: Any, **kwargs: Any) -> list[Any]:
        lookups.append(host)
        await answer.wait()
        raise socket.gaierror(socket.EAI_NONAME, "not known")

    monkeypatch.setattr(loop, "getaddrinfo", hanging)
    for _ in range(3):
        with pytest.raises(RigRefused, match="no answer"):
            await Rigctld("rig.invalid", 4532, 0.05).probe()
    assert lookups == ["rig.invalid"], "one lookup at a time, not one thread per attempt"
    answer.set()
    await until(lambda: not rigconnect._looking_up)
