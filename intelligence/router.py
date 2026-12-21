"""Cost-bounded local/cloud routing with explicit, observable fallback behavior."""
from __future__ import annotations

import os
from typing import Any
from .providers import OllamaProvider, OpenAICompatibleProvider, ProviderError


class IntelligenceRouter:
    def __init__(self, local: Any, cloud: Any | None = None,
                 cloud_max_requests: int = 5, cloud_fallback: bool = True,
                 force_cloud: bool = False):
        if cloud_max_requests < 0:
            raise ValueError("cloud_max_requests cannot be negative")
        self.local = local
        self.cloud = cloud
        self.cloud_max_requests = cloud_max_requests
        self.cloud_fallback = cloud_fallback
        self.force_cloud = force_cloud
        self.cloud_requests = 0
        self.last_route = "local"

    @staticmethod
    def complexity(prompt: str) -> str:
        text = prompt.lower()
        hard_signals = ("architecture", "integrate", "refactor", "debug", "multiple files",
                        "production pipeline", "root cause", "cross-module", "system design")
        score = sum(1 for signal in hard_signals if signal in text)
        if len(prompt) > 9000 or score >= 2:
            return "advanced"
        if len(prompt) > 3000 or score == 1:
            return "standard"
        return "simple"

    def generate(self, prompt: str) -> str:
        wants_cloud = self.cloud is not None and self.cloud_requests < self.cloud_max_requests
        if wants_cloud and (self.force_cloud or self.complexity(prompt) == "advanced"):
            try:
                self.cloud_requests += 1
                self.last_route = "cloud"
                return self.cloud.generate(prompt)
            except Exception as exc:
                if not self.cloud_fallback:
                    raise ProviderError(f"Cloud route failed and fallback is disabled: {exc}") from exc
                self.last_route = "local-fallback"
        else:
            self.last_route = "local"
        return self.local.generate(prompt)


def build_router(model: str, ollama_url: str, timeout: int,
                 provider: str = "auto") -> IntelligenceRouter:
    """Build the configured router. Cloud is opt-in by presence of an API key."""
    if provider not in {"auto", "local", "hybrid", "cloud"}:
        raise ValueError("provider must be auto, local, hybrid, or cloud")
    local = OllamaProvider(ollama_url, model, timeout)
    key = os.environ.get("JARVIS_CLOUD_API_KEY", "").strip()
    cloud = None
    if provider in {"auto", "hybrid", "cloud"} and key:
        cloud = OpenAICompatibleProvider(
            os.environ.get("JARVIS_CLOUD_BASE_URL", "https://api.openai.com/v1"),
            os.environ.get("JARVIS_CLOUD_MODEL", "gpt-4.1-mini"), key, timeout,
        )
    if provider == "cloud" and cloud is None:
        raise ValueError("--provider cloud requires JARVIS_CLOUD_API_KEY")
    if provider == "hybrid" and cloud is None:
        raise ValueError("--provider hybrid requires JARVIS_CLOUD_API_KEY")
    try:
        cap = int(os.environ.get("JARVIS_CLOUD_MAX_REQUESTS", "5"))
    except ValueError as exc:
        raise ValueError("JARVIS_CLOUD_MAX_REQUESTS must be a non-negative integer") from exc
    return IntelligenceRouter(local, cloud, cap,
                              os.environ.get("JARVIS_CLOUD_FALLBACK", "true").lower() not in {"0", "false", "no"},
                              force_cloud=(provider == "cloud"))
