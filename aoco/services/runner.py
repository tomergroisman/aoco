import subprocess
import sys


class RunnerService:
    @staticmethod
    def run_python_script(filename: str, *args: str) -> str:
        result = subprocess.run(
            [sys.executable, str(filename), *args], capture_output=True, text=True
        )
        if result.returncode:
            detail = result.stderr.strip() or result.stdout.strip() or f"exit code {result.returncode}"
            raise RuntimeError(f"Solution failed:\n{detail}")
        return result.stdout.strip()
