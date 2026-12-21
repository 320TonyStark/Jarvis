"""Strictly free local-only intelligence routing."""
from __future__ import annotations
from typing import Any
from .providers import OllamaProvider

class IntelligenceRouter:
    """Stable provider-neutral interface backed exclusively by local Ollama."""
    def __init__(self, local: Any):
        self.local, self.last_route = local, "local"
    @staticmethod
    def complexity(prompt: str) -> str:
        """Classify task size for diagnostics only; never changes provider or cost."""
        text = prompt.lower()
        signals = ("architecture", "integrate", "refactor", "debug", "multiple files",
                   "production pipeline", "root cause", "cross-module", "system design")
        score = sum(1 for signal in signals if signal in text)
        if len(prompt) > 9000 or score >= 2:
            return "advanced"
        if len(prompt) > 3000 or score == 1:
            return "standard"
        return "simple"
    def generate(self, prompt: str) -> str:
        self.last_route = "local"
        return self.local.generate(prompt)

def build_router(model: str, ollama_url: str, timeout: int,
                 provider: str = "auto") -> IntelligenceRouter:
    """Build a local-only router. Cloud/API configuration is deliberately ignored."""
    if provider not in {"auto", "local"}:
        raise ValueError("Jarvis is free-only: provider must be auto or local")
    return IntelligenceRouter(OllamaProvider(ollama_url, model, timeout))
