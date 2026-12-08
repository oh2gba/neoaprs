"""The program under the warning at the top of PROTOCOL.md runs against the test suite's daemon: it
prints a packet heard and the message it sends itself.
"""

import asyncio
import importlib.util
import sys
from types import ModuleType
from pathlib import Path

from tests.support.air import message_info, on_air
from tests.support.env import PATIENCE_SEC, Env, until

ROOT = Path(__file__).resolve().parent.parent


def generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("gen_protocol", ROOT / "scripts" / "gen-protocol.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_document_starts_with_the_warning_and_carries_the_program_as_the_tests_run_it() -> None:
    text = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    gen = generator()
    first = text.splitlines()[0]
    assert first.startswith("**Warning: this API can change in any version") and "no guarantee at all" in first
    assert f"```python\n{gen.EXAMPLE}```" in text
    assert text.index("```python") < text.index("## Connection, the host and the headers")


async def test_the_program_prints_each_packet_and_sends_its_message(tmp_path: Path) -> None:
    e = Env(tmp_path, web=True)
    await e.start()
    program = tmp_path / "client.py"
    program.write_text(generator().EXAMPLE, encoding="utf-8")
    child = await asyncio.create_subprocess_exec(
        sys.executable,
        "-I",
        str(program),
        str(e.port),
        str(e.ctl.data_dir),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    lines: list[str] = []

    async def read() -> None:
        assert child.stdout is not None
        while line := await child.stdout.readline():
            lines.append(line.decode().rstrip())

    reader = asyncio.ensure_future(read())
    try:
        await until(lambda: any(line.startswith("out ") and ":Hello from my program" in line for line in lines))
        e.feed(on_air("OH2RDG-7", message_info("OH2GBA", "Moi!", "12")))
        await until(lambda: any(line.startswith("in OH2RDG-7 > APRS ") and "Moi!" in line for line in lines))
    finally:
        child.kill()
        await child.wait()
        await asyncio.wait_for(reader, PATIENCE_SEC)
        await e.stop()


def test_the_manual_and_the_site_link_to_the_file_once_each() -> None:
    manual = (ROOT / "docs" / "manual" / "commands.md").read_text(encoding="utf-8")
    site = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    assert manual.count("](../../PROTOCOL.md)") == 1
    assert site.count("https://github.com/oh2gba/neoaprs/blob/master/PROTOCOL.md") == 1
