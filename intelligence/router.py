"""Explicit provider routing; local Ollama remains the safe default."""
from __future__ import annotations
from typing import Any
from .providers import AnthropicProvider, OllamaProvider

class IntelligenceRouter:
    """Stable provider-neutral interface; hosted providers require explicit opt-in."""
    def __init__(self, local: Any, route: str = "local"):
        self.local, self.last_route, self.route = local, route, route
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
        self.last_route = self.route
        return self.local.generate(prompt)

def build_router(model: str, ollama_url: str, timeout: int,
                 provider: str = "auto") -> IntelligenceRouter:
    """Build an explicitly selected provider; never auto-route to paid APIs."""
    if provider in {"auto", "local"}:
        return IntelligenceRouter(OllamaProvider(ollama_url, model, timeout), "local")
    if provider == "anthropic":
        return IntelligenceRouter(AnthropicProvider(model, timeout=timeout), "anthropic")
    raise ValueError("provider must be auto, local, or anthropic")
