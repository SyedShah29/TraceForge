from __future__ import annotations
import sys
import time

from .sandbox import SandboxExecutor, StepResult

DOCKER_IMAGE = "python:3.11-alpine"


class DockerExecutor(SandboxExecutor):
    """
    Docker-based executor using python:3.11-alpine (~55 MB).
    Each step runs in a fresh container (--rm) that is auto-deleted on exit.
    Disk footprint: 55 MB flat, no accumulation.
    """

    name = "docker"

    def __init__(self, image: str = DOCKER_IMAGE, mem_limit: str = "256m") -> None:
        self.image = image
        self.mem_limit = mem_limit
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import docker
                self._client = docker.from_env()
                # Ensure image exists locally (pull once)
                try:
                    self._client.images.get(self.image)
                except Exception:
                    print(f"[TraceForge] Pulling {self.image} (one-time, ~55 MB)...")
                    self._client.images.pull(self.image)
            except ImportError:
                raise RuntimeError(
                    "docker package not installed. Run: pip install docker"
                )
            except Exception as e:
                raise RuntimeError(
                    f"Docker is not running or not accessible: {e}\n"
                    "Start Docker Desktop or fall back to SubprocessExecutor."
                )
        return self._client

    def _build_command(self, action: str, command: str) -> list[str]:
        if action == "python":
            return ["python3", "-c", command]
        elif action in ("bash", "file_write", "file_read", "api_call"):
            return ["sh", "-c", command]
        return None

    def run(self, action: str, command: str, timeout: int = 120) -> StepResult:
        cmd = self._build_command(action, command)
        if cmd is None:
            return StepResult(stdout="", stderr=f"Unsupported action: {action}", returncode=1)

        t0 = time.monotonic()
        try:
            client = self._get_client()
            output = client.containers.run(
                image=self.image,
                command=cmd,
                remove=True,          # auto-deleted after run — no disk accumulation
                mem_limit=self.mem_limit,
                network_mode="bridge",
                stdout=True,
                stderr=True,
                detach=False,
            )
            latency_ms = int((time.monotonic() - t0) * 1000)
            text = output.decode("utf-8", errors="replace") if isinstance(output, bytes) else str(output)
            return StepResult(stdout=text, stderr="", returncode=0, latency_ms=latency_ms)

        except Exception as e:
            err_str = str(e)
            # Docker returns exit errors — extract returncode from error if available
            returncode = 1
            if hasattr(e, "exit_status"):
                returncode = e.exit_status
            if hasattr(e, "stderr") and e.stderr:
                err_str = e.stderr.decode("utf-8", errors="replace") if isinstance(e.stderr, bytes) else str(e.stderr)
            latency_ms = int((time.monotonic() - t0) * 1000)
            return StepResult(stdout="", stderr=err_str, returncode=returncode, latency_ms=latency_ms)
