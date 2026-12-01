from dataclasses import dataclass
import os
import re
import subprocess
import sys


class SolutionExecutionError(RuntimeError):
    """A solution exited unsuccessfully; its output is safe to display."""


@dataclass
class SolutionOutput:
    answer: str
    display_answer: str
    logs: str


class RunnerService:
    @staticmethod
    def run_python_script(filename: str, *args: str) -> SolutionOutput:
        env = os.environ.copy()
        if sys.stderr.isatty() and "NO_COLOR" not in env:
            env.setdefault("PYTHON_COLORS", "1")
        result = subprocess.run(
            [sys.executable, str(filename), *args], capture_output=True, text=True, env=env
        )
        if result.returncode:
            detail = "\n".join(output.strip() for output in (result.stdout, result.stderr) if output.strip())
            raise SolutionExecutionError(detail or f"Solution exited with code {result.returncode}")
        lines = result.stdout.splitlines()
        while lines and not _strip_ansi(lines[-1]).strip():
            lines.pop()
        if not lines:
            raise SolutionExecutionError("Solution produced no answer on stdout.")
        display_answer = lines.pop().strip()
        answer = _strip_ansi(display_answer).strip()
        if not answer:
            raise SolutionExecutionError("Solution produced no answer on stdout.")
        logs = "\n".join(part for part in ("\n".join(lines).strip(), result.stderr.strip()) if part)
        return SolutionOutput(answer=answer, display_answer=display_answer, logs=logs)


def _strip_ansi(value: str) -> str:
    return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", value)
