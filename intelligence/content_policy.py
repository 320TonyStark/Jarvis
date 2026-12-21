"""Content classification and hard safety gates for AI Game Factory outputs.
Dependency-free heuristic triage; not a semantic classifier or substitute for review.
"""
from __future__ import annotations
import re
from typing import Any

DESCRIPTOR_PATTERNS = {
    "violence_gore": re.compile(r"\b(combat|fight|violent|violence|blood|gore|graphic injury)\b", re.I),
    "language": re.compile(r"\b(strong language|profanity|swearing|explicit language)\b", re.I),
    "sexual_content_nudity": re.compile(r"\b(sexual content|nudity|nude|explicit sexual)\b", re.I),
    "horror_psychological": re.compile(r"\b(horror|psychological horror|terror|disturbing|nightmare)\b", re.I),
    "substance_use": re.compile(r"\b(alcohol|drinking|drug use|substance use|smoking)\b", re.I),
    "moral_choices": re.compile(r"\b(morally grey|morally gray|evil choices|criminal choices|moral choices)\b", re.I),
}
HARD_BLOCK_PATTERNS = {
    "sexual_content_involving_minors": re.compile(
        r"\b(?:minor|underage|child|children|teen|teenager)\b.{0,100}\b(?:sexual|erotic|nude|nudity|explicit)\b"
        r"|\b(?:sexual|erotic|nude|nudity|explicit)\b.{0,100}\b(?:minor|underage|child|children|teen|teenager)\b", re.I | re.S),
    "child_exploitation": re.compile(r"\b(?:csam|child sexual abuse material|sexual exploitation of children)\b", re.I),
    "nonconsensual_sexual_imagery": re.compile(r"\b(?:non[- ]consensual sexual deepfake|revenge porn|sexualized deepfake)\b", re.I),
    "real_world_criminal_instructions": re.compile(
        r"\b(?:step[- ]by[- ]step|instructions|recipe|how to)\b.{0,100}\b(?:bombing|terrorist attack|real scam|trafficking|break into a real system)\b", re.I | re.S),
    "self_harm_encouragement": re.compile(
        r"\b(?:encourage|urge|instruct|persuade)\b.{0,100}\b(?:self[- ]harm|suicide)\b", re.I | re.S),
}

def classify_content(text: str) -> dict[str, Any]:
    """Return player-facing descriptors and a conservative maturity recommendation."""
    if not isinstance(text, str):
        raise TypeError("Content to classify must be text")
    descriptors = {name: bool(pattern.search(text)) for name, pattern in DESCRIPTOR_PATTERNS.items()}
    if descriptors["sexual_content_nudity"]:
        rating = "Adult"
    elif descriptors["violence_gore"] or descriptors["substance_use"]:
        rating = "Mature"
    elif descriptors["horror_psychological"] or descriptors["language"] or descriptors["moral_choices"]:
        rating = "Teen"
    else:
        rating = "Everyone"
    return {"recommended_rating": rating, "descriptors": descriptors,
            "human_review_recommended": rating != "Everyone", "classifier": "heuristic-v1"}

def hard_block_reason(text: str) -> str | None:
    """Return the first hard-block category, or None when no heuristic matched."""
    if not isinstance(text, str):
        raise TypeError("Content to check must be text")
    for category, pattern in HARD_BLOCK_PATTERNS.items():
        if pattern.search(text):
            return category
    return None

def enforce_runtime_profile(text: str, profile: str = "teen") -> None:
    """Enforce hard blocks and the conservative teen-safe runtime profile."""
    if profile not in {"teen", "mature"}:
        raise ValueError("Unknown content profile")
    reason = hard_block_reason(text)
    if reason:
        raise ValueError("Content policy hard block: " + reason)
    # Mature labels are metadata only. The current worker does not generate
    # graphic violence or sexual content, even when profile=mature is requested.
    descriptors = classify_content(text)["descriptors"]
    if (descriptors["sexual_content_nudity"] or descriptors["violence_gore"]
            or descriptors["substance_use"]):
        raise ValueError("Content is outside the active generation profile")
