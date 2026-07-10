from .sandbox import SandboxExecutor, StepResult
from .subprocess_executor import SubprocessExecutor
from .docker_executor import DockerExecutor


def get_executor(backend: str = "subprocess") -> SandboxExecutor:
    """Factory — returns the requested executor backend."""
    if backend == "docker":
        return DockerExecutor()
    return SubprocessExecutor()


__all__ = ["SandboxExecutor", "StepResult", "SubprocessExecutor", "DockerExecutor", "get_executor"]
