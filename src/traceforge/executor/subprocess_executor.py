from __future__ import annotations
import os
import subprocess
import sys
import time
from pathlib import Path

from .sandbox import SandboxExecutor, StepResult


class SubprocessExecutor(SandboxExecutor):
    """
    Lightweight executor — runs each step in a subprocess.
    Uses the current working directory by default (safe for LLM-generated code).
    Pass cwd= to isolate to a specific directory.
    """

    name = "subprocess"

    def __init__(self) -> None:
        self._is_windows = sys.platform == "win32"

    def _shell_prefix(self) -> list[str]:
        return ["cmd", "/c"] if self._is_windows else ["bash", "-c"]

    def _python_cmd(self) -> list[str]:
        return [sys.executable, "-c"]

    def run(self, action: str, command: str, timeout: int = 120, cwd: str | None = None) -> StepResult:
        if action == "python":
            cmd = self._python_cmd() + [command]
        elif action in ("bash", "file_write", "file_read", "api_call"):
            cmd = self._shell_prefix() + [command]
        else:
            return StepResult(stdout="", stderr=f"Unsupported action: {action}", returncode=1)

        work_dir = cwd or os.getcwd()
        t0 = time.monotonic()
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=work_dir,
                timeout=timeout,
            )
            latency_ms = int((time.monotonic() - t0) * 1000)
            return StepResult(
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode,
                latency_ms=latency_ms,
            )
        except subprocess.TimeoutExpired:
            return StepResult(stdout="", stderr=f"Timed out after {timeout}s", returncode=-1)
        except Exception as e:
            return StepResult(stdout="", stderr=str(e), returncode=1)
