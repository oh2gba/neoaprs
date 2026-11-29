"""Ask a running page what scripts/windowprobe/probe.js finds, every few seconds, until the map is
drawn or the limit has passed; each answer is a line of FILE.jsonl and a short line on stdout.

  look.py sock PATH       --out FILE.jsonl [--limit S]   the macOS app's web view (neoaprs_window_probe.py)
  look.py cdp PORT        --out FILE.jsonl [--limit S]   a Chromium page (Qt WebEngine) by its debugging port
  look.py safari URL      --out FILE.jsonl [--limit S] [--shot PNG]   Safari through safaridriver
  look.py send PATH JSON  one request to the macOS app's web view ({"js": ...}, {"snapshot": PNG},
                          {"save": PATH}); its value printed, exit code 1 on an error

Exit code 0: the map was drawn; 3: the limit passed without it; 1: the page could not be asked at all.
"""

import argparse
import base64
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = (HERE / "probe.js").read_text(encoding="utf-8")
RECORD = (HERE / "record.js").read_text(encoding="utf-8")


def send(path: str, asked: dict) -> object:
    conn = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    conn.settimeout(30)
    with conn:
        conn.connect(path)
        conn.sendall((json.dumps(asked) + "\n").encode())
        data = b""
        while not data.endswith(b"\n"):
            part = conn.recv(65536)
            if not part:
                break
            data += part
    reply = json.loads(data)
    if "error" in reply:
        raise RuntimeError(reply["error"])
    return reply.get("value")


def via_socket(path: str):
    return lambda script: send(path, {"js": script})


def via_cdp(port: int):
    import asyncio

    from tornado.httpclient import AsyncHTTPClient
    from tornado.websocket import websocket_connect

    async def send(ws, number: int, method: str, params: dict) -> object:
        ws.write_message(json.dumps({"id": number, "method": method, "params": params}))
        while True:
            message = await asyncio.wait_for(ws.read_message(), 20)
            if message is None:
                raise RuntimeError("the debugging connection closed")
            reply = json.loads(message)
            if reply.get("id") == number:
                if "error" in reply:
                    raise RuntimeError(json.dumps(reply["error"])[:300])
                return reply.get("result", {})

    async def connect():
        answer = await AsyncHTTPClient().fetch(f"http://127.0.0.1:{port}/json", request_timeout=5)
        pages = [t for t in json.loads(answer.body) if t.get("type") == "page" and t.get("url", "").startswith("http")]
        if not pages:
            raise RuntimeError("no page with an http address")
        return await websocket_connect(pages[0]["webSocketDebuggerUrl"], connect_timeout=5)

    async def setup() -> None:
        # the recorder before the page's own scripts: put in for new documents, then the page loaded again
        ws = await connect()
        await send(ws, 1, "Page.addScriptToEvaluateOnNewDocument", {"source": RECORD})
        await send(ws, 2, "Page.reload", {})
        await asyncio.sleep(2)
        ws.close()

    async def run(expression: str) -> object:
        ws = await connect()
        result = await send(ws, 1, "Runtime.evaluate", {"expression": expression, "returnByValue": True})
        ws.close()
        if isinstance(result, dict) and "exceptionDetails" in result:
            raise RuntimeError(json.dumps(result["exceptionDetails"])[:300])
        return result.get("result", {}).get("value") if isinstance(result, dict) else None

    asyncio.run(setup())
    return lambda script: asyncio.run(run(script))


class Safari:
    def __init__(self, port: int) -> None:
        self.base = f"http://127.0.0.1:{port}"
        self.session = ""

    def call(self, method: str, path: str, body: object = None) -> object:
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data=data, method=method)  # noqa: S310 (safaridriver on the loopback)
        request.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(request, timeout=60) as answer:  # noqa: S310
            return json.loads(answer.read() or b"null").get("value")

    def start(self, url: str) -> None:
        caps = {"capabilities": {"alwaysMatch": {"browserName": "safari"}}}
        self.session = self.call("POST", "/session", caps)["sessionId"]
        self.call("POST", f"/session/{self.session}/window/rect", {"x": 0, "y": 0, "width": 1280, "height": 800})
        self.call("POST", f"/session/{self.session}/url", {"url": url})
        self.call("POST", f"/session/{self.session}/execute/sync", {"script": RECORD, "args": []})
        # a new size makes the map draw again, now with the recorder in place
        self.call("POST", f"/session/{self.session}/window/rect", {"width": 1279, "height": 800})

    def ask(self, script: str) -> object:
        return self.call(
            "POST", f"/session/{self.session}/execute/sync", {"script": f"return (\n{script}\n);", "args": []}
        )

    def shot(self, path: Path) -> None:
        path.write_bytes(base64.b64decode(str(self.call("GET", f"/session/{self.session}/screenshot"))))

    def stop(self) -> None:
        if self.session:
            self.call("DELETE", f"/session/{self.session}")


def summary(found: dict) -> str:
    rec = found.get("recorder") or {}
    read = rec.get("read") or {}
    gl = found.get("gl") or {}
    return (
        f"canvas {found.get('canvas')} webgl2 {gl.get('webgl2', {}).get('ok')} webgl {gl.get('webgl', {}).get('ok')}"
        f" renderer {gl.get('webgl2', {}).get('renderer') or gl.get('webgl', {}).get('renderer')}"
        f" frames {rec.get('frames')} colours {len(read.get('colours') or {})} errors {len(found.get('errors') or [])}"
        f" drawn {found.get('drawn')}"
    )


def watch(ask, out: Path, limit: float, every: float = 3.0) -> int:
    start = time.monotonic()
    asked = False
    with out.open("a", encoding="utf-8") as log:
        while True:
            elapsed = time.monotonic() - start
            try:
                found = json.loads(str(ask(PROBE)))
                asked = True
            except Exception as e:
                found = {"error": f"{type(e).__name__}: {e}"}
            found["elapsed"] = round(elapsed, 1)
            log.write(json.dumps(found) + "\n")
            log.flush()
            print(f"look: {found['elapsed']:5.1f} s: {found.get('error') or summary(found)}", flush=True)
            if found.get("drawn"):
                print(f"look: the map is drawn after {found['elapsed']} s")
                return 0
            if elapsed >= limit:
                print(f"look: the map was not drawn in {limit:.0f} s")
                return 3 if asked else 1
            time.sleep(every)


def screen(code: int, path: Path | None) -> int:
    if path is not None:
        subprocess.run(["screencapture", "-x", str(path)], check=False)
        print(f"look: the screen saved in {path.name}, {'the map drawn' if code == 0 else 'the map not drawn'}")
    return code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("how", choices=["sock", "cdp", "safari"])
    parser.add_argument("where")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=float, default=60.0)
    parser.add_argument("--shot", type=Path)
    parser.add_argument("--screen", type=Path, help="screencapture the whole screen once the looking ends")
    parser.add_argument("--driver-port", type=int, default=4444)
    if sys.argv[1:2] == ["send"]:
        try:
            print(json.dumps(send(sys.argv[2], json.loads(sys.argv[3]))))
        except (OSError, RuntimeError, ValueError) as e:
            print(f"look: {e}", file=sys.stderr)
            return 1
        return 0
    args = parser.parse_args()
    if args.how == "sock":
        return screen(watch(via_socket(args.where), args.out, args.limit), args.screen)
    if args.how == "cdp":
        return screen(watch(via_cdp(int(args.where)), args.out, args.limit), args.screen)
    driver = subprocess.Popen(["safaridriver", "--port", str(args.driver_port)])
    safari = Safari(args.driver_port)
    try:
        for _ in range(40):
            try:
                urllib.request.urlopen(f"{safari.base}/status", timeout=2)  # noqa: S310
                break
            except OSError:
                time.sleep(0.5)
        safari.start(args.where)
        code = screen(watch(safari.ask, args.out, args.limit), args.screen)
        if args.shot:
            safari.shot(args.shot)
        return code
    finally:
        try:
            safari.stop()
        except Exception as e:
            print(f"look: the Safari session did not end: {e}")
        driver.terminate()


if __name__ == "__main__":
    sys.exit(main())
