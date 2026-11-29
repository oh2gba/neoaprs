"""The scripted rigctld and flrig stand-ins of tests/support/fakerig.py: each behaviour answers, waits, drops and
closes as the real program does in that case, in the test's loop and as a process of its own."""

import asyncio
import getopt
import socket
import subprocess
import sys
import xmlrpc.client
from pathlib import Path

import pytest

from tests.support import fakerig
from tests.support.env import idle_for, until
from tests.support.fakerig import Behaviour, FakeFlrig, FakeRigctld
from tests.support.patience import PATIENCE_SEC
from tests.support.ptyline import posix_only


class Client:
    """One connection to a stand-in, as NeoAPRS's link holds it: a line out, the answer's lines back."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader, self.writer = reader, writer

    @classmethod
    async def to(cls, port: int, host: str = "127.0.0.1") -> "Client":
        return cls(*await asyncio.open_connection(host, port))

    def send(self, line: str) -> None:
        self.writer.write(line.encode() + b"\n")

    async def answer(self, lines: int = 1) -> list[str]:
        return [
            (await asyncio.wait_for(self.reader.readline(), PATIENCE_SEC)).decode().rstrip("\n") for _ in range(lines)
        ]

    async def ask(self, line: str, lines: int = 1) -> list[str]:
        self.send(line)
        return await self.answer(lines)

    async def until_closed(self) -> bytes:
        """What came before the stand-in closed the connection."""
        return await asyncio.wait_for(self.reader.read(), PATIENCE_SEC)

    def close(self) -> None:
        self.writer.transport.abort()


async def started(**fields: object) -> FakeRigctld:
    return await FakeRigctld(**fields).start()  # type: ignore[arg-type]


async def test_answers_like_rigctld_with_the_rig_open_and_notes_every_line_with_its_time_and_connection() -> None:
    fake = await started(
        pathname="/dev/ttyUSB3", hz=7_054_100, rig_mode="USB", passband=2400, conf={"poll_interval": "0"}
    )
    loop = asyncio.get_running_loop()
    before = loop.time()
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("\\get_conf rig_pathname") == ["rig_pathname=/dev/ttyUSB3"]
        assert await rig.ask("\\get_conf poll_interval") == ["poll_interval=0"]
        assert await rig.ask("\\get_conf no_such_token") == ["RPRT -1"]
        assert await rig.ask("f") == ["7054100"]
        assert await rig.ask("m", 2) == ["USB", "2400"]
        assert await rig.ask("F 14107000") == ["RPRT 0"] and await rig.ask("f") == ["14107000"]
        assert await rig.ask("T 1") == ["RPRT 0"] and await rig.ask("t") == ["1"]
        assert await rig.ask("T 0") == ["RPRT 0"] and await rig.ask("t") == ["0"]
        assert await rig.ask("\\dump_state") == ["RPRT -4"]
    finally:
        rig.close()
    second = await Client.to(fake.port)
    try:
        assert await second.ask("f") == ["14107000"]
    finally:
        second.close()
    assert fake.heard(1)[:4] == ["\\get_conf rig_pathname", "\\get_conf poll_interval", "\\get_conf no_such_token", "f"]
    assert fake.heard(2) == ["f"] and fake.connections == 2
    assert all(before <= line.at <= loop.time() for line in fake.lines)
    assert [line.at for line in fake.lines] == sorted(line.at for line in fake.lines)
    assert [k.on for k in fake.keyed] == [True, False] and len(fake.said) == len(fake.lines)


async def test_listens_on_a_port_the_system_chose_and_is_ended_by_its_handle() -> None:
    one, two = await started(), await started()
    assert one.port and two.port and one.port != two.port
    await one.die()
    with pytest.raises(OSError):
        await Client.to(one.port)
    rig = await Client.to(two.port)
    try:
        assert await rig.ask("f") == ["14074000"]
    finally:
        rig.close()


async def test_a_radio_that_is_off_reads_answers_nothing_and_closes_each_connection_after_its_time() -> None:
    fake = await started(behaviour=Behaviour.RADIO_OFF, close_after=0.3)
    loop = asyncio.get_running_loop()
    for _ in range(2):
        rig = await Client.to(fake.port)
        began = loop.time()
        rig.send("\\get_conf rig_pathname")
        assert await rig.until_closed() == b""
        assert loop.time() - began >= fake.close_after
    assert fake.unanswered == 2 and fake.heard() == ["\\get_conf rig_pathname"] * 2 and fake.said == []


async def test_a_cable_pulled_silences_the_open_connection_and_the_next_until_it_is_plugged_in_again() -> None:
    fake = await started(behaviour=Behaviour.CABLE_PULLED, close_after=0.2)
    rig = await Client.to(fake.port)
    assert await rig.ask("f") == ["14074000"]
    fake.pull()
    rig.send("f")
    assert await rig.until_closed() == b""
    later = await Client.to(fake.port)
    later.send("f")
    assert await later.until_closed() == b""
    fake.plug_in()
    back = await Client.to(fake.port)
    try:
        assert await back.ask("f") == ["14074000"]
    finally:
        back.close()
    assert fake.unanswered == 2 and fake.heard(1) == ["f", "f"] and fake.heard(2) == ["f"]


async def test_a_hand_turned_dial_reads_its_new_value_from_its_time_on_and_a_set_before_it_is_overturned() -> None:
    fake = await started()
    loop = asyncio.get_running_loop()
    rig = await Client.to(fake.port)
    try:
        at = loop.time() + 0.2
        fake.hand_turn(14_105_500, at)
        assert fake.behaviour is Behaviour.HAND_TURN
        assert await rig.ask("F 14107000") == ["RPRT 0"] and await rig.ask("f") == ["14107000"]
        await until(lambda: loop.time() >= at)
        assert await rig.ask("f") == ["14105500"]
        assert await rig.ask("F 7054100") == ["RPRT 0"] and await rig.ask("f") == ["7054100"], "a turn happens once"
    finally:
        rig.close()


async def test_a_cached_rigctld_echoes_the_set_frequency_for_its_cache_time_then_reads_the_rig() -> None:
    fake = await started(behaviour=Behaviour.CACHED, cache_sec=0.2, lands_on=14_107_010)
    loop = asyncio.get_running_loop()
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("F 14107000") == ["RPRT 0"]
        set_at = loop.time()
        assert await rig.ask("f") == ["14107000"]
        await until(lambda: loop.time() - set_at >= fake.cache_sec)
        assert await rig.ask("f") == ["14107010"]
    finally:
        rig.close()


async def test_refuses_the_chosen_commands_with_the_chosen_code_and_changes_nothing() -> None:
    fake = await started(behaviour=Behaviour.REFUSES)
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("F 14107000") == ["RPRT -1"] and await rig.ask("f") == ["14074000"]
        assert await rig.ask("T 1") == ["RPRT -1"] and await rig.ask("t") == ["0"] and fake.keyed == []
        fake.refused, fake.refuse_code = frozenset({"F"}), -9
        assert await rig.ask("F 14107000") == ["RPRT -9"]
        assert await rig.ask("T 1") == ["RPRT 0"] and fake.ptt == 1
    finally:
        rig.close()


async def test_a_slow_rigctld_answers_one_command_at_a_time_each_after_its_delay() -> None:
    fake = await started(behaviour=Behaviour.SLOW, delay=0.2)
    rig = await Client.to(fake.port)
    try:
        rig.send("f")
        rig.send("T 1")
        assert await rig.answer(2) == ["14074000", "RPRT 0"]
    finally:
        rig.close()
    (f, _), (said_f, said_t) = fake.lines, fake.said
    assert said_f.at - f.at >= fake.delay and said_t.at - said_f.at >= fake.delay
    assert fake.keyed[0].on and said_t.text == "RPRT 0\n"


async def test_a_foreign_rigctld_names_another_port_and_answers_the_rest() -> None:
    fake = await started(behaviour=Behaviour.FOREIGN, pathname="/dev/ttyUSB0", foreign="/dev/ttyUSB9")
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("\\get_conf rig_pathname") == ["rig_pathname=/dev/ttyUSB9"]
        assert await rig.ask("f") == ["14074000"]
    finally:
        rig.close()


async def test_a_rigctld_that_exits_takes_the_key_down_ends_without_an_answer_and_its_successor_finds_the_radio_keyed() -> (
    None
):
    fake = await started(behaviour=Behaviour.EXITS)
    rig = await Client.to(fake.port)
    assert await rig.ask("t") == ["0"]
    rig.send("T 1")
    assert await rig.until_closed() == b""
    assert fake.exited.is_set() and fake.ptt == 1 and fake.heard() == ["t", "T 1"]
    with pytest.raises(OSError):
        await Client.to(fake.port)
    again = await fake.restarted()
    assert again.port == fake.port and again.behaviour is Behaviour.ANSWERS
    rig = await Client.to(again.port)
    try:
        assert await rig.ask("t") == ["1"]
        assert await rig.ask("T 0") == ["RPRT 0"] and await rig.ask("t") == ["0"]
    finally:
        rig.close()


async def test_a_rigctld_told_to_exit_drops_its_connections_at_once() -> None:
    fake = await started()
    rig = await Client.to(fake.port)
    assert await rig.ask("f") == ["14074000"]
    await fake.exit()
    assert await rig.until_closed() == b"" and fake.exited.is_set()


async def test_an_empty_mode_is_an_empty_first_line_and_the_frequency_still_answers() -> None:
    fake = await started(behaviour=Behaviour.EMPTY_MODE)
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("m", 2) == ["", "3000"]
        assert await rig.ask("f") == ["14074000"]
    finally:
        rig.close()


async def test_the_behaviour_may_be_switched_during_a_test() -> None:
    fake = await started()
    rig = await Client.to(fake.port)
    try:
        assert await rig.ask("m", 2) == ["PKTUSB", "3000"]
        fake.behaviour = Behaviour.EMPTY_MODE
        assert await rig.ask("m", 2) == ["", "3000"]
        fake.behaviour = Behaviour.FOREIGN
        assert await rig.ask("\\get_conf rig_pathname") == ["rig_pathname=/dev/ttyUSB9"]
    finally:
        rig.close()


async def flrig_call(fake: FakeFlrig, method: str, *params: object) -> object:
    reader, writer = await asyncio.open_connection("127.0.0.1", fake.port)
    try:
        body = xmlrpc.client.dumps(params, method).encode()
        writer.write(
            b"POST /RPC2 HTTP/1.1\r\nContent-Type: text/xml\r\nContent-length: %d\r\n\r\n%s" % (len(body), body)
        )
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), PATIENCE_SEC)
        length = next(int(f.split(b":")[1]) for f in head.split(b"\r\n") if f.lower().startswith(b"content-length:"))
        (value,), _ = xmlrpc.client.loads((await reader.readexactly(length)).decode())
        return value
    finally:
        writer.transport.abort()


async def test_flrig_without_a_radio_names_none_but_answers_its_made_up_frequency_and_mode_and_refuses_a_set() -> None:
    fake = await FakeFlrig(online=False).start()
    assert await flrig_call(fake, "rig.get_xcvr") == ""
    assert await flrig_call(fake, "rig.get_vfo") == "14070000"
    assert await flrig_call(fake, "rig.get_mode") == "USB"
    assert await flrig_call(fake, "rig.set_verify_frequency", 7054100.0) == 0
    assert fake.vfo_hz == 14_105_000 and [call[0] for call in fake.calls][-1] == "rig.set_verify_frequency"
    assert fake.calls[-1][1] == (7054100.0,)


async def test_flrig_with_a_radio_names_it_reads_and_sets_its_frequency() -> None:
    fake = await FakeFlrig(xcvr="FTX-1", rig_mode="D-U").start()
    assert await flrig_call(fake, "rig.get_xcvr") == "FTX-1"
    assert await flrig_call(fake, "rig.get_mode") == "D-U"
    assert await flrig_call(fake, "rig.set_verify_frequency", 7054100.0) == 1
    assert await flrig_call(fake, "rig.get_vfo") == "7054100"
    fake.online = False
    assert await flrig_call(fake, "rig.get_xcvr") == ""


def test_rigctlds_options_are_read_as_it_reads_them() -> None:
    assert fakerig.rigctld_options(
        ["-m", "1040", "--rig-file=/dev/ttyUSB0", "-s", "38400", "-T", "127.0.0.1", "-t5000", "-C", "a=1,b=2", "-vv"]
    ) == [("-m", "1040"), ("-r", "/dev/ttyUSB0"), ("-s", "38400"), ("-T", "127.0.0.1"), ("-t", "5000")] + [
        ("-C", "a=1,b=2"),
        ("-v", ""),
        ("-v", ""),
    ]
    with pytest.raises(getopt.GetoptError):
        fakerig.rigctld_options(["-q"])


# ---- as a process of its own


def chosen_port() -> int:
    """A port as NeoAPRS chooses one for its rigctld: bound on the loopback by the system, then let go."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


async def run(tmp_path: Path, command: list[str], *rigctld: str) -> asyncio.subprocess.Process:
    return await asyncio.create_subprocess_exec(
        *command, *rigctld, cwd=tmp_path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


async def ended(process: asyncio.subprocess.Process) -> int:
    return await asyncio.wait_for(process.wait(), PATIENCE_SEC)


async def connected(port: int) -> Client:
    clients: list[Client] = []

    async def tried() -> bool:
        try:
            clients.append(await Client.to(port))
        except OSError:
            return False
        return True

    deadline = asyncio.get_running_loop().time() + PATIENCE_SEC
    while not await tried():
        assert asyncio.get_running_loop().time() < deadline, "the stand-in did not listen"
        await idle_for(0.02)
    return clients[0]


async def test_the_program_listens_where_its_command_line_says_answers_for_its_cat_port_and_ends_on_sigterm(
    tmp_path: Path,
) -> None:
    port = chosen_port()
    args = ["-m", "1040", "-r", "/dev/ttyUSB0", "-T", "127.0.0.1", "-t", str(port), "-C", "cache_timeout=0"]
    process = await run(tmp_path, fakerig.program(), *args)
    try:
        rig = await connected(port)
        try:
            assert await rig.ask("\\get_conf rig_pathname") == ["rig_pathname=/dev/ttyUSB0"]
            assert await rig.ask("T 1") == ["RPRT 0"] and await rig.ask("t") == ["1"]
        finally:
            rig.close()
        assert fakerig.runs(tmp_path) == [args]
        process.terminate()
        status = await ended(process)
        assert status == 0 or sys.platform == "win32", "rigctld's own SIGTERM handler ends it cleanly"
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def test_the_program_that_exits_on_the_key_down_ends_with_a_crash_status(tmp_path: Path) -> None:
    port = chosen_port()
    process = await run(tmp_path, fakerig.program(Behaviour.EXITS), "-m", "1", "-T", "127.0.0.1", "-t", str(port))
    try:
        rig = await connected(port)
        rig.send("T 1")
        assert await rig.until_closed() == b""
        assert await ended(process) == fakerig.CRASH_STATUS
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()


async def test_a_program_started_again_after_a_crash_finds_the_radio_keyed_and_each_notes_what_it_read(
    tmp_path: Path,
) -> None:
    for behaviour, line in ((Behaviour.EXITS, "T 1"), (Behaviour.ANSWERS, "t")):
        port = chosen_port()
        process = await run(tmp_path, fakerig.program(behaviour), "-m", "1", "-T", "127.0.0.1", "-t", str(port))
        try:
            rig = await connected(port)
            if behaviour is Behaviour.EXITS:
                rig.send(line)
                assert await rig.until_closed() == b"" and await ended(process) == fakerig.CRASH_STATUS
            else:
                assert await rig.ask(line) == ["1"], "the radio stayed keyed"
                assert await rig.ask("T 0") == ["RPRT 0"] and await rig.ask("t") == ["0"]
                rig.close()
        finally:
            if process.returncode is None:
                process.kill()
                await process.wait()
    read = fakerig.heard(tmp_path)
    first, second = dict.fromkeys(pid for pid, _ in read)
    assert read == [(first, "T 1"), (second, "t"), (second, "T 0"), (second, "t")]


async def test_the_program_on_a_port_another_listens_on_or_without_a_port_ends_as_rigctld_does_when_it_cannot_listen(
    tmp_path: Path,
) -> None:
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        taken.listen()
        port = taken.getsockname()[1]
        process = await run(tmp_path, fakerig.program(), "-m", "1", "-T", "127.0.0.1", "-t", str(port))
        assert await ended(process) == fakerig.BIND_FAILED
    process = await run(tmp_path, fakerig.program(), "-m", "1", "-T", "127.0.0.1")
    assert await ended(process) == fakerig.BIND_FAILED
    assert len(fakerig.runs(tmp_path)) == 2


async def test_the_program_told_to_exit_listens_on_nothing_and_ends_with_its_status(tmp_path: Path) -> None:
    port = chosen_port()
    process = await run(tmp_path, fakerig.program(exit_status=1), "-m", "1", "-T", "127.0.0.1", "-t", str(port))
    assert await ended(process) == 1
    with pytest.raises(OSError):
        await Client.to(port)


@posix_only
async def test_the_program_that_ignores_sigterm_runs_on_until_it_is_killed(tmp_path: Path) -> None:
    port = chosen_port()
    process = await run(tmp_path, fakerig.program(ignore_term=True), "-m", "1", "-T", "127.0.0.1", "-t", str(port))
    try:
        (await connected(port)).close()
        process.terminate()
        await idle_for(0.3)
        assert process.returncode is None
    finally:
        process.kill()
        await process.wait()
