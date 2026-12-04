import asyncio
import codecs
from dataclasses import dataclass
import os
import re
import signal
import sys


class SolutionExecutionError(RuntimeError):
    """A solution exited unsuccessfully; its output has already been displayed."""


@dataclass
class SolutionOutput:
    answer: str
    display_answer: str


class RunnerService:
    @staticmethod
    async def run_python_script(filename: str, *args: str) -> SolutionOutput:
        env = os.environ.copy()
        if sys.stderr.isatty() and "NO_COLOR" not in env:
            env.setdefault("PYTHON_COLORS", "1")
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-u", str(filename), *args,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            env=env, start_new_session=(os.name == "posix"),
        )
        stdout_parts = []

        async def stream_output(stream, output, captured=None):
            decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
            while chunk := await stream.read(4096):
                text = decoder.decode(chunk)
                if captured is not None:
                    captured.append(text)
                output.write(text)
                output.flush()
            tail = decoder.decode(b"", final=True)
            if tail:
                if captured is not None:
                    captured.append(tail)
                output.write(tail)
                output.flush()

        readers = [
            asyncio.create_task(stream_output(process.stdout, sys.stdout, stdout_parts)),
            asyncio.create_task(stream_output(process.stderr, sys.stderr)),
        ]
        try:
            await asyncio.gather(*readers)
            code = await process.wait()
        except BaseException:
            await _stop_process(process)
            for reader in readers:
                reader.cancel()
            await asyncio.gather(*readers, return_exceptions=True)
            raise

        if code:
            raise SolutionExecutionError(f"Solution exited with code {code}.")
        lines = "".join(stdout_parts).splitlines()
        while lines and not _strip_ansi(lines[-1]).strip():
            lines.pop()
        if not lines:
            raise SolutionExecutionError("Solution produced no answer on stdout.")
        display_answer = lines[-1].strip()
        answer = _strip_ansi(display_answer).strip()
        return SolutionOutput(answer=answer, display_answer=display_answer)


async def _stop_process(process):
    # Solutions may start children; terminate their process group before restarting.
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGTERM)
        elif process.returncode is None:
            process.terminate()
    except ProcessLookupError:
        pass
    try:
        await asyncio.wait_for(process.wait(), timeout=1)
    except asyncio.TimeoutError:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            elif process.returncode is None:
                process.kill()
        except ProcessLookupError:
            pass
        await process.wait()


def _strip_ansi(value: str) -> str:
    return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", value)
