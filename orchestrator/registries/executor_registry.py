from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from orchestrator.executors import (
    AiderPatchExecutor,
    CodexExecExecutor,
    DeepSeekFlashExecutor,
    DeepSeekLowExecutor,
    DeepSeekProExecutor,
    Executor,
    ExecutorPool,
    OpenHandsDockerExecutor,
    ScriptExecutor,
)
from orchestrator.state import ExecutorName

ExecutorFactory = Callable[[], Executor]


@dataclass
class ExecutorRegistry:
    factories: dict[ExecutorName, ExecutorFactory] = field(default_factory=dict)

    def register(self, name: ExecutorName, factory: ExecutorFactory) -> None:
        self.factories[name] = factory

    def create(self, name: ExecutorName) -> Executor:
        if name not in self.factories:
            raise KeyError(f"executor not registered: {name}")
        return self.factories[name]()

    def create_pool(self) -> ExecutorPool:
        return ExecutorPool({name: factory() for name, factory in self.factories.items()})

    def names(self) -> list[ExecutorName]:
        return sorted(self.factories)


def default_executor_registry() -> ExecutorRegistry:
    registry = ExecutorRegistry()
    registry.register("codex_exec", CodexExecExecutor)
    registry.register("deepseek_flash", DeepSeekFlashExecutor)
    registry.register("deepseek_low", DeepSeekLowExecutor)
    registry.register("deepseek_pro", DeepSeekProExecutor)
    registry.register("deepseek_pro_1", lambda: DeepSeekProExecutor(name="deepseek_pro_1"))
    registry.register("deepseek_pro_2", lambda: DeepSeekProExecutor(name="deepseek_pro_2"))
    registry.register("deepseek_pro_3", lambda: DeepSeekProExecutor(name="deepseek_pro_3"))
    registry.register("aider", AiderPatchExecutor)
    registry.register("openhands_docker", OpenHandsDockerExecutor)
    registry.register("script", ScriptExecutor)
    return registry
