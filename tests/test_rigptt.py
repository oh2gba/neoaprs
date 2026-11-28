"""The clients of flrig and rigctld (neoaprs/rigptt.py) against stand-ins that answer in pieces, slowly,
with garbage, with too much, or reset the connection: every failure is a RigRefused, never another error."""

import asyncio
import socket
from typing import Any

import pytest

from neoaprs import mercury, rigptt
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
    await until(lambda: not rigptt._looking_up)
