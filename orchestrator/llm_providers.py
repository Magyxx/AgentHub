from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any


def load_local_env(root: str | Path = ".") -> None:
    """Load optional local env files without overriding process env."""
    root_path = Path(root)
    for name in (".env.local", ".env"):
        env_path = root_path / name
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


@dataclass(frozen=True)
class DeepSeekConfig:
    api_key: str
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-v4-flash"
    timeout_sec: int = 120
    max_tokens: int = 4000
    temperature: float = 0.2

    @classmethod
    def from_env(
        cls,
        *,
        model_env: str = "DEEPSEEK_FLASH_MODEL",
        default_model: str = "deepseek-v4-flash",
    ) -> "DeepSeekConfig | None":
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key:
            return None
        return cls(
            api_key=api_key,
            base_url=os.getenv("DEEPSEEK_BASE_URL", cls.base_url),
            model=os.getenv(model_env, os.getenv("DEEPSEEK_LOW_MODEL", default_model)),
            timeout_sec=int(os.getenv("DEEPSEEK_TIMEOUT_SEC", str(cls.timeout_sec))),
            max_tokens=int(os.getenv("DEEPSEEK_MAX_TOKENS", str(cls.max_tokens))),
            temperature=float(os.getenv("DEEPSEEK_TEMPERATURE", str(cls.temperature))),
        )


class DeepSeekClient:
    def __init__(self, config: DeepSeekConfig) -> None:
        self.config = config

    def chat(self, *, system: str, user: str) -> str:
        endpoint = self.config.base_url.rstrip("/") + "/chat/completions"
        payload: dict[str, Any] = {
            "model": self.config.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
        }
        request = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout_sec) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"DeepSeek API HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"DeepSeek API request failed: {exc.reason}") from exc
        return body["choices"][0]["message"]["content"]
