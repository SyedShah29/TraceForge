from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class StepResult:
    stdout: str
    stderr: str
    returncode: int
    latency_ms: int = 0

    @property
    def observation(self) -> str:
        parts = [self.stdout]
        if self.stderr:
            parts.append(self.stderr)
        return "\n".join(p for p in parts if p).strip()

    @property
    def success(self) -> bool:
        return self.returncode == 0


class SandboxExecutor(ABC):
    """Abstract base for all TraceForge execution backends."""

    name: str = "base"

    @abstractmethod
    def run(self, action: str, command: str, timeout: int = 120) -> StepResult:
        """Execute a single step and return its result."""
        ...

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} executor={self.name!r}>"
