"""The WebSocket client's inflating of compressed messages (neoaprs/websocketclient.py)."""

import asyncio
import ssl

import pytest

from neoaprs.websocketclient import Inflater, WebSocketClient, WebSocketError


def test_a_compressed_message_that_does_not_inflate_is_a_websocket_error() -> None:
    with pytest.raises(WebSocketError):
        Inflater("permessage-deflate").message(b"\xff\xfe not deflate at all")


@pytest.mark.parametrize("error", [ssl.SSLError(1, "bad record mac"), TimeoutError(), ConnectionResetError()])
async def test_a_connection_that_breaks_in_any_way_is_a_lost_connection_not_an_exception(error: OSError) -> None:
    reader = asyncio.StreamReader()
    reader.set_exception(error)
    client = WebSocketClient(reader, None)  # type: ignore[arg-type]
    assert await client.recv() is None and client.closed and client.lost
