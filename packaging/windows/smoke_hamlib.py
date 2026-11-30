"""The rigctld a package of NeoAPRS carries, as the release workflow checks it on every system:
`smoke_hamlib.py PROGRAM VERSION` asks the program who it is (`--version` must name Hamlib VERSION),
then starts it once on Hamlib's Dummy rig (model 1, which opens no device) on a loopback port the
system gives, asks it for the dial, checks that the port does not answer on this computer's other
addresses and that the system's table of sockets shows it listening on 127.0.0.1 alone (`/proc/net/tcp`
on Linux, `lsof` on macOS, `netstat -ano` on Windows as packaging/windows/smoke_mercury.py reads it), so
the check holds on a computer with no other address, and ends it by its handle. No serial port, no
sound device. Only the standard library is used, so any Python runs it."""

import ipaddress
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LOOPBACK = "127.0.0.1"
DUMMY = "1"
WAIT_SEC = 20.0
STOP_SEC = 10.0
RUN_SEC = 60.0
# A documentation address (RFC 5737): a UDP socket "connected" to it learns this computer's own
# address of the default route, and sends nothing.
PROBE = ("192.0.2.1", 9)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((LOOPBACK, 0))
        return int(probe.getsockname()[1])


def own_addresses() -> set[str]:
    """Return this computer's IPv4 addresses other than the loopback (none in a container without a network)."""
    found: set[str] = set()
    try:
        found.update(str(info[4][0]) for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(PROBE)
            found.add(str(probe.getsockname()[0]))
        except OSError:
            pass
    return {
        address
        for address in found
        if not ipaddress.ip_address(address).is_loopback and not ipaddress.ip_address(address).is_unspecified
    }


def answers(address: str, port: int, timeout: float = 2.0) -> str:
    """Return rigctld's answer to `f` at the address, or "" when nothing listens there."""
    try:
        with socket.create_connection((address, port), timeout=timeout) as link:
            link.sendall(b"f\n")
            return link.recv(256).decode("ascii", "replace").strip()
    except OSError:
        return ""


def _kernel_address(text: str) -> str:
    """An address of /proc/net/tcp or tcp6 (hex, each 32-bit word in the host's order, little-endian here)."""
    raw = bytes.fromhex(text)
    return str(ipaddress.ip_address(b"".join(raw[i : i + 4][::-1] for i in range(0, len(raw), 4))))


def listening(port: int) -> set[str] | None:
    """Return the addresses the system's table shows listening on PORT; None where it is read otherwise (Windows)."""
    if sys.platform.startswith("linux"):
        found: set[str] = set()
        for name in ("/proc/net/tcp", "/proc/net/tcp6"):
            try:
                lines = Path(name).read_text(encoding="ascii").splitlines()[1:]
            except OSError:
                continue
            for line in lines:
                fields = line.split()
                if len(fields) < 4 or fields[3] != "0A":  # 0A: LISTEN
                    continue
                address, _, hex_port = fields[1].rpartition(":")
                if int(hex_port, 16) == port:
                    found.add(_kernel_address(address))
        return found
    if sys.platform == "darwin":
        said = subprocess.run(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-Fn"], capture_output=True, text=True, timeout=RUN_SEC
        )
        return {line[1:].rpartition(":")[0].strip("[]") for line in said.stdout.splitlines() if line.startswith("n")}
    return None


def check_version(program: Path, version: str) -> str:
    said = subprocess.run(
        [str(program), "--version"], capture_output=True, text=True, timeout=RUN_SEC, creationflags=NO_WINDOW
    )
    text = (said.stdout + said.stderr).strip()
    if f"Hamlib {version}" not in text:
        raise SystemExit(f"smoke_hamlib: {program.name} --version says {text!r}, not Hamlib {version}")
    return text.splitlines()[0]


def check_dummy(program: Path) -> str:
    """Start the Dummy rig on a free loopback port, read its dial, end it; return what was seen."""
    port = free_port()
    with tempfile.TemporaryDirectory(prefix="rigctld-smoke-", ignore_cleanup_errors=True) as folder:
        out = open(Path(folder) / "rigctld.out", "wb")
        child = subprocess.Popen(
            [str(program), "-m", DUMMY, "-T", LOOPBACK, "-t", str(port)],
            cwd=folder,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=subprocess.STDOUT,
            creationflags=NO_WINDOW,
        )
        try:
            deadline = time.monotonic() + WAIT_SEC
            dial = answers(LOOPBACK, port)
            while not dial and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.2)
                dial = answers(LOOPBACK, port)
            elsewhere = sorted(address for address in own_addresses() if answers(address, port, 1.0))
            others = sorted(own_addresses())
            table = listening(port)
            netstat = windows_listeners(child.pid, port) if sys.platform == "win32" else ""
        finally:
            child.terminate()
            try:
                child.wait(STOP_SEC)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            out.close()
            log = (Path(folder) / "rigctld.out").read_text(encoding="utf-8", errors="replace")
    tail = "\n".join(log.splitlines()[-20:])
    if not dial.split("\n")[0].isdigit():
        raise SystemExit(f"smoke_hamlib: the Dummy rig on {LOOPBACK}:{port} gave no dial ({dial!r}):\n{tail}")
    if elsewhere:
        raise SystemExit(f"smoke_hamlib: the Dummy rig's port {port} answers on {elsewhere}, not on {LOOPBACK} alone")
    if table is not None and table != {LOOPBACK}:
        raise SystemExit(
            f"smoke_hamlib: the Dummy rig's port {port} listens on {sorted(table)}, not on {LOOPBACK} alone"
        )
    if netstat:
        raise SystemExit(f"smoke_hamlib: {netstat}")
    shut = f"not answering on {', '.join(others)}" if others else "this computer has no other address"
    return (
        f"the Dummy rig answered f with {dial.split()[0]} on {LOOPBACK}:{port} ({shut}); ended with {child.returncode}"
    )


def windows_listeners(pid: int, port: int) -> str:
    """Return "" when `netstat -ano` shows process PID listening on PORT at 127.0.0.1 alone, else what it shows."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import smoke_mercury  # packaging/windows/smoke_mercury.py: the reading of netstat's table

    found = smoke_mercury.listening(smoke_mercury.table(), pid)
    problem = smoke_mercury.verdict(found, {port})
    return f"netstat -ano: {problem} (sockets of process {pid}: {found})" if problem else ""


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print(__doc__)
        return 0 if args[:1] in (["-h"], ["--help"]) else 2
    program, version = Path(args[0]), args[1]
    if not program.is_file():
        print(f"smoke_hamlib: {program} is not there", file=sys.stderr)
        return 1
    print(f"smoke_hamlib: {check_version(program, version)}")
    print(f"smoke_hamlib: {check_dummy(program)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
