from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ModelProfile:
    profile_id: str
    provider: str
    model_env: str
    default_model: str
    intended_use: str


@dataclass
class ModelRegistry:
    profiles: dict[str, ModelProfile] = field(default_factory=dict)

    def register(self, profile: ModelProfile) -> None:
        self.profiles[profile.profile_id] = profile

    def get(self, profile_id: str) -> ModelProfile:
        if profile_id not in self.profiles:
            raise KeyError(f"model profile not registered: {profile_id}")
        return self.profiles[profile_id]

    def describe(self) -> list[dict[str, str]]:
        return [profile.__dict__ for profile in self.profiles.values()]


def default_model_registry() -> ModelRegistry:
    registry = ModelRegistry()
    registry.register(
        ModelProfile(
            profile_id="codex_high",
            provider="codex",
            model_env="CODEX_MODEL",
            default_model="codex-default",
            intended_use="治理、复杂实现、关键审查",
        )
    )
    registry.register(
        ModelProfile(
            profile_id="deepseek_pro",
            provider="deepseek",
            model_env="DEEPSEEK_PRO_MODEL",
            default_model="deepseek-v4-pro",
            intended_use="中坚分析任务和长期研究员对话",
        )
    )
    registry.register(
        ModelProfile(
            profile_id="deepseek_flash",
            provider="deepseek",
            model_env="DEEPSEEK_FLASH_MODEL",
            default_model="deepseek-v4-flash",
            intended_use="低成本简单任务",
        )
    )
    return registry
