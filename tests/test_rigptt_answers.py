"""What the clients of flrig and rigctld (neoaprs/rigptt.py) send, and how they read every answer the
programs can give: each `RPRT` form, flrig's empty and offline answers, a status that is no 200, a
length that is missing or too big, a fault, an answer cut short; the host and port forms."""

import asyncio
import logging
import socket
import struct
import sys
import xmlrpc.client
from typing import Any

import pytest

from neoaprs import rigptt
from neoaprs.rigptt import Flrig, Rigctld, RigRefused, ptt_for
from tests.support.rigscript import FLRIG_DONE, ScriptedServer, flrig_int, http_answer, xml_value
from tests.support.virtualtime import virtual_time

ANSWER_SEC = 0.5


async def rigctld(*answers: bytes | None) -> tuple[ScriptedServer, Rigctld]:
    server = await ScriptedServer("line", list(answers)).start()
    return server, Rigctld("127.0.0.1", server.port, ANSWER_SEC)


async def flrig(*answers: bytes | None) -> tuple[ScriptedServer, Flrig]:
    server = await ScriptedServer("http", list(answers)).start()
    return server, Flrig("127.0.0.1", server.port, ANSWER_SEC)


def call_of(request: bytes) -> tuple[str, tuple[Any, ...]]:
    params, method = xmlrpc.client.loads(request.split(b"\r\n\r\n", 1)[1].decode())
    return str(method), params


# rigctld


@pytest.mark.parametrize(("on", "state"), [(True, b"1\n"), (True, b"2\n"), (True, b"3\n"), (False, b"0\n")])
async def test_rigctld_is_sent_its_set_then_its_get_on_one_connection_and_believed(on: bool, state: bytes) -> None:
    server, rig = await rigctld(b"RPRT 0\n", state)
    await rig.set(on)
    assert server.requests == [f"T {int(on)}\n".encode(), b"t\n"]
    assert server.connections == 1
    await asyncio.wait_for(_ended(server, 1), 2.0)


async def _ended(server: ScriptedServer, n: int) -> None:
    while server.ended < n:
        await asyncio.sleep(0.01)


async def test_rigctld_closes_its_connection_after_each_command_so_the_program_serves_the_next() -> None:
    server, rig = await rigctld(b"RPRT 0\n", b"1\n", b"0\n")
    await rig.set(True)
    await rig.probe()
    assert server.connections == 2 and server.requests[-1] == b"t\n"
    await asyncio.wait_for(_ended(server, 2), 2.0)


@pytest.mark.parametrize(
    ("on", "state", "answered"), [(True, b"0\n", True), (False, b"1\n", False), (False, b"2\n", False)]
)
async def test_rigctld_saying_the_ptt_is_not_what_was_asked_is_a_refusal_that_says_whether_it_keyed(
    on: bool, state: bytes, answered: bool
) -> None:
    _, rig = await rigctld(b"RPRT 0\n", state)
    with pytest.raises(RigRefused) as e:
        await rig.set(on)
    words = state.decode().strip()
    assert str(e.value) == f"rigctld at 127.0.0.1:{rig.port} says the PTT is '{words}' after it was set to {int(on)}"
    assert e.value.answered is answered


async def test_rigctld_saying_a_keyed_rig_is_unkeyed_after_a_key_up_is_not_taken_for_one_keyed() -> None:
    _, rig = await rigctld(b"RPRT 0\n", b"3\n")
    with pytest.raises(RigRefused, match="says the PTT is '3' after it was set to 0"):
        await rig.set(False)


@pytest.mark.parametrize("reply", [b"RPRT -1\n", b"RPRT -5\n", b"RPRT -9\n", b"RPRT 1\n", b"0\n", b"\n"])
async def test_any_answer_to_a_set_but_rprt_0_is_a_refusal_that_may_have_keyed(reply: bytes) -> None:
    _, rig = await rigctld(reply, b"1\n")
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == f"rigctld at 127.0.0.1:{rig.port} answered {reply.decode().strip()!r} to T 1"
    assert e.value.answered is False


async def test_a_long_rigctld_answer_is_cut_in_the_refusal() -> None:
    _, rig = await rigctld(b"RPRT -1 " + b"x" * 200 + b"\n", b"1\n")
    with pytest.raises(RigRefused) as e:
        await rig.set(False)
    assert f"answered {('RPRT -1 ' + 'x' * 200)[:40]!r} to T 0" in str(e.value)
    _, rig = await rigctld(b"RPRT 0\n", b"9" * 200 + b"\n")
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert f"the PTT is {'9' * 40!r} after" in str(e.value)


async def test_answers_ended_by_a_carriage_return_and_line_feed_are_read() -> None:
    _, rig = await rigctld(b"RPRT 0\r\n", b"1\r\n", b"0\r\n")
    await rig.set(True)
    await rig.probe()


@pytest.mark.parametrize("unreadable", [b"RPRT -4\n", b"RPRT -11\n"])
async def test_a_rig_whose_ptt_cannot_be_read_is_believed_and_said_once_in_the_log(
    unreadable: bytes, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, "neoaprs.rig")
    server, rig = await rigctld(b"RPRT 0\n", unreadable, b"RPRT 0\n", unreadable, unreadable)
    await rig.set(True)
    await rig.set(False)
    await rig.probe()
    said = [r for r in caplog.records if "cannot read the rig's PTT" in r.getMessage()]
    assert len(said) == 1 and said[0].levelno == logging.INFO
    words = unreadable.decode().strip()
    assert said[0].getMessage() == f"{rig.describe()} cannot read the rig's PTT ({words}): its answer to T is taken"


@pytest.mark.parametrize("state", [b"0\n", b"1\n", b"2\n", b"3\n"])
async def test_a_probe_takes_every_state_of_the_ptt(state: bytes) -> None:
    server, rig = await rigctld(state)
    await rig.probe()
    assert server.requests == [b"t\n"]


@pytest.mark.parametrize("answer", [b"RPRT -1\n", b"RPRT -5\n", b"4\n", b"yes\n"])
async def test_a_probe_answered_with_no_state_is_a_refusal(answer: bytes) -> None:
    _, rig = await rigctld(answer)
    with pytest.raises(RigRefused) as e:
        await rig.probe()
    words = answer.decode().strip()
    assert str(e.value) == f"rigctld at 127.0.0.1:{rig.port} answered {words!r} when asked for the PTT"


async def test_a_rigctld_answer_cut_before_its_line_ends_is_a_hang_up_that_may_have_keyed() -> None:
    server = await ScriptedServer("line", [b"RPRT 0\n"]).start()

    async def cut(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readline()
        writer.write(b"RPRT 0\n")
        await reader.readline()
        writer.write(b"1")
        await writer.drain()
        writer.close()

    cutter = await asyncio.start_server(cut, "127.0.0.1", 0)
    try:
        rig = Rigctld("127.0.0.1", cutter.sockets[0].getsockname()[1], ANSWER_SEC)
        with pytest.raises(RigRefused) as e:
            await rig.set(True)
        assert str(e.value) == f"{rig.describe()} hung up" and e.value.answered is False
    finally:
        cutter.close()
        await server.stop()


async def test_a_rigctld_line_over_the_limit_is_a_refusal() -> None:
    _, rig = await rigctld(b"1" * (rigptt.MAX_ANSWER_BYTES + 10) + b"\n")
    with pytest.raises(RigRefused, match=f"rigctld at 127.0.0.1:{rig.port}: "):
        await rig.probe()


async def test_a_long_rigctld_line_within_the_limit_is_read() -> None:
    _, rig = await rigctld(b"RPRT 0" + b" " * 60000 + b"\n", b"1\n")
    await rig.set(True)


# flrig


async def test_flrig_is_sent_an_http_post_of_set_ptt_with_an_integer_then_get_ptt() -> None:
    server, rig = await flrig(FLRIG_DONE, flrig_int(1))
    await rig.set(True)
    assert [call_of(r) for r in server.requests] == [("rig.set_ptt", (1,)), ("rig.get_ptt", ())]
    head, body = server.requests[0].split(b"\r\n\r\n", 1)
    lines = head.decode().split("\r\n")
    assert lines[0] == "POST /RPC2 HTTP/1.1"
    assert f"Host: 127.0.0.1:{rig.port}" in lines and "Content-Type: text/xml" in lines
    assert f"Content-Length: {len(body)}" in lines
    assert b"<int>1</int>" in body, "an integer, as flrig's set_ptt takes (n:i), not a boolean"
    assert server.connections == 2


async def test_flrig_is_sent_0_for_a_key_up() -> None:
    server, rig = await flrig(FLRIG_DONE, flrig_int(0))
    await rig.set(False)
    assert call_of(server.requests[0]) == ("rig.set_ptt", (0,))
    assert b"<int>0</int>" in server.requests[0]


async def test_flrig_is_probed_by_its_version() -> None:
    server, rig = await flrig(http_answer(xml_value("<value>2.0.05</value>")))
    await rig.probe()
    assert [call_of(r)[0] for r in server.requests] == ["main.get_version"]


async def test_flrig_offline_answers_0_to_set_ptt_a_refusal_that_keyed_nothing() -> None:
    server, rig = await flrig(flrig_int(0))
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == "flrig has no radio connected, or its XML-RPC control is switched off"
    assert e.value.answered is True and len(server.requests) == 1


@pytest.mark.parametrize("answer", [flrig_int(1), http_answer(xml_value("<value><string>ok</string></value>"))])
async def test_flrig_answering_set_ptt_with_anything_but_0_is_asked_for_the_state(answer: bytes) -> None:
    server, rig = await flrig(answer, flrig_int(1))
    await rig.set(True)
    assert len(server.requests) == 2


async def test_flrig_answering_two_values_to_set_ptt_is_asked_for_the_state() -> None:
    two = '<?xml version="1.0"?><methodResponse><params><param><value><i4>0</i4></value></param><param><value><i4>0</i4></value></param></params></methodResponse>'
    server, rig = await flrig(http_answer(two), flrig_int(1))
    await rig.set(True)
    assert len(server.requests) == 2


@pytest.mark.parametrize(("on", "state", "answered"), [(True, 0, True), (False, 1, False)])
async def test_flrig_saying_the_ptt_is_not_what_was_asked_is_a_refusal_that_says_whether_it_keyed(
    on: bool, state: int, answered: bool
) -> None:
    _, rig = await flrig(FLRIG_DONE, flrig_int(state))
    with pytest.raises(RigRefused) as e:
        await rig.set(on)
    assert str(e.value) == f"flrig says the PTT is {state} after it was set to {int(on)}"
    assert e.value.answered is answered


async def test_flrig_giving_no_state_after_a_set_is_a_refusal_that_may_have_keyed() -> None:
    _, rig = await flrig(FLRIG_DONE, FLRIG_DONE)
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == "flrig says the PTT is None after it was set to 1" and e.value.answered is False


async def test_flrig_saying_a_long_state_is_cut_in_the_refusal() -> None:
    _, rig = await flrig(FLRIG_DONE, http_answer(xml_value(f"<value><string>{'y' * 100}</string></value>")))
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == f"flrig says the PTT is {repr('y' * 100)[:20]} after it was set to 1"


@pytest.mark.parametrize("status", ["HTTP/1.1 500 Internal Server Error", "HTTP/1.1 404 Not Found", "HTTP/1.0 2000 X"])
async def test_flrig_answering_with_a_status_that_is_no_200_is_a_refusal(status: str) -> None:
    _, rig = await flrig(http_answer(xml_value(""), status=status))
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == f"flrig answered {status!r}" and e.value.answered is False


async def test_a_long_status_line_is_cut_in_the_refusal() -> None:
    status = "HTTP/1.1 503 " + "z" * 200
    _, rig = await flrig(http_answer(xml_value(""), status=status))
    with pytest.raises(RigRefused) as e:
        await rig.probe()
    assert str(e.value) == f"flrig answered {status[:80]!r}"


@pytest.mark.parametrize("status", ["HTTP/1.1 200", "HTTP/1.0 200 OK"])
async def test_a_200_without_its_words_or_of_http_1_0_is_taken(status: str) -> None:
    _, rig = await flrig(http_answer(xml_value("<value>2.0.05</value>"), status=status))
    await rig.probe()


@pytest.mark.parametrize("field", ["Content-Length", "content-length", "CONTENT-LENGTH"])
async def test_the_length_of_flrigs_answer_is_found_whatever_the_case_of_its_name(field: str) -> None:
    body = xml_value("<value>2.0.05</value>")
    answer = f"HTTP/1.1 200 OK\r\nServer: XMLRPC++ 0.8\r\n{field}: {len(body)}\r\nContent-Type: text/xml\r\n\r\n{body}"
    _, rig = await flrig(answer.encode())
    await rig.probe()


@pytest.mark.parametrize("length", ["", "abc", "-5", "1.5", str(rigptt.MAX_ANSWER_BYTES + 1)])
async def test_an_answer_whose_length_is_missing_unreadable_or_too_big_is_a_refusal(length: str) -> None:
    _, rig = await flrig(http_answer(xml_value(""), length=length))
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == "flrig's answer has no length" and e.value.answered is False


async def test_an_answer_with_no_length_field_is_a_refusal() -> None:
    _, rig = await flrig(b"HTTP/1.1 200 OK\r\nContent-Type: text/xml\r\n\r\n" + xml_value("").encode())
    with pytest.raises(RigRefused, match="flrig's answer has no length"):
        await rig.probe()


async def test_an_answer_of_the_largest_length_is_read() -> None:
    body = xml_value("<value>2.0.05</value>")
    body += " " * (rigptt.MAX_ANSWER_BYTES - len(body))
    _, rig = await flrig(http_answer(body))
    await rig.probe()


async def test_a_length_with_spaces_around_it_is_read() -> None:
    body = xml_value("<value>2.0.05</value>")
    answer = f"HTTP/1.1 200 OK\r\nContent-length:   {len(body)}  \r\n\r\n{body}"
    _, rig = await flrig(answer.encode())
    await rig.probe()


async def test_a_fault_from_flrig_is_a_refusal_naming_the_call_and_the_fault() -> None:
    fault = xmlrpc.client.dumps(xmlrpc.client.Fault(1, "no such method " + "w" * 200), methodresponse=True)
    _, rig = await flrig(http_answer(fault))
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    assert str(e.value) == f"flrig refused rig.set_ptt: {('no such method ' + 'w' * 200)[:80]}"
    assert e.value.answered is False


@pytest.mark.parametrize(("body", "error"), [("<foo", "ExpatError"), ("<foo/>", "ResponseError")])
async def test_an_answer_that_is_no_xml_rpc_is_a_refusal_naming_the_call(body: str, error: str) -> None:
    _, rig = await flrig(http_answer(body))
    with pytest.raises(RigRefused) as e:
        await rig.probe()
    assert str(e.value) == f"flrig's answer to main.get_version cannot be read: {error}"


async def test_an_answer_in_bytes_that_are_no_utf8_is_read() -> None:
    body = xml_value("<value>2.0.05</value>").encode() + b"<!-- \xff -->"
    answer = b"HTTP/1.1 200 OK\r\nContent-length: %d\r\n\r\n" % len(body) + body
    _, rig = await flrig(answer)
    await rig.probe()


async def test_an_answer_shorter_than_its_length_is_a_hang_up() -> None:
    async def short(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-length: 500\r\n\r\n<?xml")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(short, "127.0.0.1", 0)
    try:
        rig = Flrig("127.0.0.1", server.sockets[0].getsockname()[1], ANSWER_SEC)
        with pytest.raises(RigRefused) as e:
            await rig.set(True)
        assert str(e.value) == f"flrig at 127.0.0.1:{rig.port} hung up" and e.value.answered is False
    finally:
        server.close()


# the connection


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="Windows answers a closed port of the loopback only after its retries: no refusal in time",
)
@pytest.mark.parametrize("kind", [Flrig, Rigctld])
async def test_nothing_listening_is_a_refusal_that_keyed_nothing(kind: type) -> None:
    server = await ScriptedServer("line").start()
    port = server.port
    await server.stop()
    rig = kind("127.0.0.1", port, ANSWER_SEC)
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    name = "flrig" if kind is Flrig else "rigctld"
    assert str(e.value) == f"{name} at 127.0.0.1:{port} refused the connection: is it running?"
    assert e.value.answered is True


@pytest.mark.parametrize("kind", [Flrig, Rigctld])
async def test_a_program_that_does_not_answer_is_given_up_at_the_limit_and_may_have_keyed(kind: type) -> None:
    server = await ScriptedServer("http" if kind is Flrig else "line", [None]).start()
    rig = kind("127.0.0.1", server.port, 0.25)
    began = asyncio.get_running_loop().time()
    with pytest.raises(RigRefused) as e:
        await rig.set(True)
    took = asyncio.get_running_loop().time() - began
    assert 0.2 <= took < 1.5
    assert str(e.value).endswith("gave no answer in 0.25 s") and e.value.answered is False


@pytest.mark.parametrize("kind", ["flrig", "rigctld"])
async def test_the_client_of_a_kind_waits_two_seconds_for_an_answer(kind: str) -> None:
    server = await ScriptedServer("http" if kind == "flrig" else "line", [None]).start()
    rig = ptt_for(kind, "127.0.0.1", server.port)
    assert isinstance(rig, Flrig if kind == "flrig" else Rigctld)
    async with virtual_time():
        with pytest.raises(RigRefused) as e:
            await rig.probe()
    assert str(e.value) == f"{kind} at 127.0.0.1:{server.port} gave no answer in 2 s"


async def test_a_reset_connection_is_a_hang_up() -> None:
    async def reset(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        await reader.readline()
        sock = writer.get_extra_info("socket")
        sock.setsockopt(
            socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("HH" if sys.platform == "win32" else "ii", 1, 0)
        )
        writer.transport.abort()

    server = await asyncio.start_server(reset, "127.0.0.1", 0)
    try:
        rig = Rigctld("127.0.0.1", server.sockets[0].getsockname()[1], ANSWER_SEC)
        with pytest.raises(RigRefused) as e:
            await rig.probe()
        assert str(e.value) == f"{rig.describe()} hung up" and e.value.answered is False
    finally:
        server.close()


async def test_an_os_error_of_the_connection_is_a_refusal_in_its_own_words(monkeypatch: pytest.MonkeyPatch) -> None:
    async def unreachable(*args: Any, **kwargs: Any) -> Any:
        raise OSError(101, "Network is unreachable")

    monkeypatch.setattr(asyncio, "open_connection", unreachable)
    with pytest.raises(RigRefused) as e:
        await Rigctld("127.0.0.1", 4532, ANSWER_SEC).probe()
    assert str(e.value) == "rigctld at 127.0.0.1:4532: Network is unreachable" and e.value.answered is False


async def test_an_os_error_without_words_is_a_refusal_with_its_own_text(monkeypatch: pytest.MonkeyPatch) -> None:
    async def odd(*args: Any, **kwargs: Any) -> Any:
        raise OSError("odd")

    monkeypatch.setattr(asyncio, "open_connection", odd)
    with pytest.raises(RigRefused) as e:
        await Flrig("127.0.0.1", 12345, ANSWER_SEC).probe()
    assert str(e.value) == "flrig at 127.0.0.1:12345: odd"


async def test_any_other_error_is_a_refusal_naming_it(monkeypatch: pytest.MonkeyPatch) -> None:
    async def broken(*args: Any, **kwargs: Any) -> Any:
        raise ValueError("bad")

    monkeypatch.setattr(asyncio, "open_connection", broken)
    with pytest.raises(RigRefused) as e:
        await Rigctld("127.0.0.1", 4532, ANSWER_SEC).set(False)
    assert str(e.value) == "rigctld at 127.0.0.1:4532: ValueError: bad" and e.value.answered is False


async def test_each_address_of_a_name_is_tried_in_turn(monkeypatch: pytest.MonkeyPatch) -> None:
    server, _ = await rigctld(b"0\n")
    tried: list[str] = []
    real = asyncio.open_connection

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.2", port)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port)),
        ]

    async def connect(address: str, port: int, **kwargs: Any) -> Any:
        tried.append(address)
        if address == "127.0.0.2":
            raise ConnectionRefusedError()
        return await real(address, port, **kwargs)

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    monkeypatch.setattr(asyncio, "open_connection", connect)
    await Rigctld("rig.localhost", server.port, ANSWER_SEC).probe()
    assert tried == ["127.0.0.2", "127.0.0.1"] and server.requests == [b"t\n"]


async def test_a_name_whose_every_address_refuses_is_a_refusal_that_keyed_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.2", port))] if host == "one.localhost" else []

    async def refuse(*args: Any, **kwargs: Any) -> Any:
        raise ConnectionRefusedError()

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    monkeypatch.setattr(asyncio, "open_connection", refuse)
    server = await ScriptedServer("line").start()
    for host in ("one.localhost", "none.localhost"):
        with pytest.raises(RigRefused) as e:
            await Rigctld(host, server.port, ANSWER_SEC).set(True)
        assert "refused the connection" in str(e.value) and e.value.answered is True


async def test_an_address_written_as_digits_is_not_looked_up(monkeypatch: pytest.MonkeyPatch) -> None:
    async def lookup(host: str, *args: Any, **kwargs: Any) -> list[Any]:
        raise AssertionError(f"looked up {host}")

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    server, rig = await rigctld(b"0\n")
    await rig.probe()
    assert server.requests == [b"t\n"]


async def test_a_lookup_that_failed_is_tried_again_at_the_next_command(monkeypatch: pytest.MonkeyPatch) -> None:
    server, _ = await rigctld(b"0\n")
    lookups: list[str] = []

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        lookups.append(host)
        if len(lookups) == 1:
            raise socket.gaierror(socket.EAI_AGAIN, "Temporary failure in name resolution")
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    rig = Rigctld("rig.localhost", server.port, ANSWER_SEC)
    with pytest.raises(RigRefused, match="Temporary failure in name resolution"):
        await rig.probe()
    await rig.probe()
    assert lookups == ["rig.localhost", "rig.localhost"] and not rigptt._looking_up


async def test_one_lookup_serves_every_command_that_waits_for_it(monkeypatch: pytest.MonkeyPatch) -> None:
    server = await ScriptedServer("line", [b"0\n", b"0\n"]).start()
    lookups: list[str] = []
    answer = asyncio.Event()

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        lookups.append(host)
        await answer.wait()
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    rig = Rigctld("rig.localhost", server.port, ANSWER_SEC)
    both = asyncio.gather(rig.probe(), rig.probe())
    await asyncio.sleep(0.05)
    answer.set()
    await both
    assert lookups == ["rig.localhost"] and len(server.requests) == 2 and not rigptt._looking_up


def test_the_host_is_named_as_written_and_its_address_in_lower_case_with_ipv6_in_brackets() -> None:
    assert Rigctld("Rig.Example", 4532).describe() == "rigctld at Rig.Example:4532"
    assert Rigctld("Rig.Example", 4532).address() == "rig.example:4532"
    assert Flrig("Rig.Example", 12345).describe() == "flrig at Rig.Example:12345"
    assert Flrig("Rig.Example", 12345).address() == "rig.example:12345"
    assert Flrig("FE80::1", 12345).address() == "[fe80::1]:12345"
    assert Rigctld("::1", 4532).describe() == "rigctld at [::1]:4532"
    assert Rigctld("::1", 4532).address() == "[::1]:4532"
    assert Flrig("10.0.0.5", 12345).address() == "10.0.0.5:12345"


def test_a_kind_gives_its_own_client_at_the_address() -> None:
    flrig_client, rigctld_client = ptt_for("flrig", "h", 1), ptt_for("rigctld", "h", 2)
    assert isinstance(flrig_client, Flrig) and flrig_client.describe() == "flrig at h:1"
    assert isinstance(rigctld_client, Rigctld) and rigctld_client.describe() == "rigctld at h:2"


async def test_a_flrig_on_a_name_is_sent_the_name_in_its_host_field(monkeypatch: pytest.MonkeyPatch) -> None:
    server, _ = await flrig(http_answer(xml_value("<value>2.0.05</value>")))

    async def lookup(host: str, port: int, **kwargs: Any) -> list[Any]:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", lookup)
    await Flrig("Rig.Localhost", server.port, ANSWER_SEC).probe()
    assert f"\r\nHost: Rig.Localhost:{server.port}\r\n".encode() in server.requests[0]


async def test_each_address_of_a_name_is_tried_once(monkeypatch: pytest.MonkeyPatch) -> None:
    server = await ScriptedServer("line").start()
    port = server.port
    await server.stop()
    tried: list[str] = []

    async def connect(address: str, port: int, **kwargs: Any) -> Any:
        tried.append(address)
        raise ConnectionRefusedError()

    monkeypatch.setattr(asyncio, "open_connection", connect)
    with pytest.raises(RigRefused, match="refused the connection"):
        await Rigctld("localhost", port, ANSWER_SEC).probe()
    assert tried and len(tried) == len(set(tried)), f"tried {tried}"


async def test_under_the_no_devices_switch_only_this_computer_is_reached(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr("neoaprs.nodevices.on", lambda: True)
    monkeypatch.setattr("neoaprs.nodevices._told", set())
    for kind in (Flrig, Rigctld):
        with pytest.raises(RigRefused) as e:
            await kind("192.0.2.1", 4532, ANSWER_SEC).set(True)
        assert "192.0.2.1:4532 refused the connection" in str(e.value) and e.value.answered is True
    for words in ("flrig", "rigctld"):
        assert said_once(caplog, f"no connection to 192.0.2.1 ({words})")
    server, rig = await rigctld(b"0\n")
    await rig.probe()
    assert server.requests == [b"t\n"]


def said_once(caplog: pytest.LogCaptureFixture, words: str) -> bool:
    return len([r for r in caplog.records if words in r.getMessage() and r.levelno == logging.WARNING]) == 1


async def test_a_long_answer_to_a_probe_is_cut_in_the_refusal() -> None:
    _, rig = await rigctld(b"RPRT -1 " + b"q" * 100 + b"\n")
    with pytest.raises(RigRefused) as e:
        await rig.probe()
    assert str(e.value) == f"{rig.describe()} answered {('RPRT -1 ' + 'q' * 100)[:40]!r} when asked for the PTT"


async def test_a_length_with_more_after_it_is_no_length() -> None:
    body = xml_value("<value>2.0.05</value>")
    answer = f"HTTP/1.1 200 OK\r\nContent-length: 5:{len(body)}\r\n\r\n{body}"
    _, rig = await flrig(answer.encode())
    with pytest.raises(RigRefused) as e:
        await rig.probe()
    assert str(e.value) == "flrig's answer has no length"
