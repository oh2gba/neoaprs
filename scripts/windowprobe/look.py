"""Ask the macOS app's web view (neoaprs_window_probe.py, on its socket PATH) what probe.js finds, every
few seconds, until the map is drawn or the limit has passed; each answer is a line of FILE.jsonl and a
short line on stdout. Used by scripts/smoke-macos-app.

  look.py sock PATH --out FILE.jsonl [--limit S]   exit code 0: the map was drawn; 3: the limit passed
                                                   without it; 1: the page could not be asked at all
  look.py send PATH JSON                           one request ({"js": ...}, {"snapshot": PNG},
                                                   {"save": PATH}); its value printed, exit code 1 on an error
"""

import argparse
import json
import socket
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE = (HERE / "probe.js").read_text(encoding="utf-8")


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


def main() -> int:
    if sys.argv[1:2] == ["send"] and len(sys.argv) == 4:
        try:
            print(json.dumps(send(sys.argv[2], json.loads(sys.argv[3]))))
        except (OSError, RuntimeError, ValueError) as e:
            print(f"look: {e}", file=sys.stderr)
            return 1
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("how", choices=["sock"])
    parser.add_argument("where")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--limit", type=float, default=60.0)
    args = parser.parse_args()
    return watch(via_socket(args.where), args.out, args.limit)


if __name__ == "__main__":
    sys.exit(main())
