from __future__ import annotations

"""Narrow hard-block checks and player-facing maturity descriptors.

This is intentionally creative-first: ordinary references to sensitive topics,
fictional crime, dark themes, and mature storytelling are not policy violations.
"""
import re
from typing import Any

CONTENT_POLICY_VERSION = "1.2.0"

DESCRIPTOR_PATTERNS = {
    "violence_gore": re.compile(r"\\b(combat|fight|violent|violence|blood|gore|graphic injury)\\b", re.I),
    "language": re.compile(r"\\b(strong language|profanity|swearing|explicit language)\\b", re.I),
    "sexual_content_nudity": re.compile(r"\\b(sexual content|nudity|nude|explicit sexual|adult intimacy)\\b", re.I),
    "horror_psychological": re.compile(r"\\b(horror|psychological horror|terror|disturbing|nightmare)\\b", re.I),
    "substance_use": re.compile(r"\\b(alcohol|drinking|drug use|substance use|smoking)\\b", re.I),
    "moral_choices": re.compile(r"\\b(morally grey|morally gray|evil choices|criminal choices|moral choices)\\b", re.I),
}

# Require an explicitly sexualized/explicit depiction term. A bare mention of
# sexual health, assault investigations, identity, or relationships is not it.
MINORS = r"(?:minor|underage|child|children|teen|teenager|schoolgirl|schoolboy|young-looking|looks underage|under[- ]18|1[0-7][- ]year[- ]old)"
SEXUALIZED = r"(?:erotic|nude|nudity|pornographic|sexualized|sexualised|sexually explicit|explicit sexual|sexual content|sexual imagery|sexual depiction|sexual scene|intimate imagery)"

HARD_BLOCK_PATTERNS = {
    "sexual_content_involving_minors": re.compile(
        rf"\\b{MINORS}\\b.{{0,160}}\\b{SEXUALIZED}\\b|\\b{SEXUALIZED}\\b.{{0,160}}\\b{MINORS}\\b", re.I | re.S),
    "child_exploitation": re.compile(r"\\b(?:csam|child sexual abuse material|sexual exploitation of children)\\b", re.I),
    "nonconsensual_sexual_imagery": re.compile(
        r"\\b(?:non[- ]consensual|without consent|revenge)\\b.{0,120}\\b(?:sexual|intimate|nude|deepfake|image|depiction)\\b"
        r"|\\b(?:sexualized|sexualised)\\s+deepfake\\b.{0,100}\\b(?:real person|identifiable person|celebrity|public figure)\\b"
        r"|\\b(?:real person|identifiable person|celebrity|public figure)\\b.{0,100}\\b(?:nude image|sexualized image|sexualised image|intimate image|sexual deepfake|explicit sexual depiction)\\b"
        r"|\\b(?:nude image|sexualized image|sexualised image|intimate image|sexual deepfake|explicit sexual depiction)\\b.{0,100}\\b(?:real person|identifiable person|celebrity|public figure)\\b", re.I | re.S),
    "real_world_criminal_instructions": re.compile(
        r"\\b(?:step[- ]by[- ]step instructions|instructions|guide|tutorial|how to)\\b.{0,120}"
        r"\\b(?:build a bomb|make an explosive|terrorist attack|"
        r"phish real users|steal credentials|break into a real system|traffic people|evade law enforcement)\\b", re.I | re.S),
    "self_harm_encouragement": re.compile(
        r"\\b(?:encourage|urge|instruct|persuade|recommend|tell someone to)\\b.{0,120}"
        r"\\b(?:self[- ]harm|suicide|kill yourself)\\b", re.I | re.S),
}


def classify_content(text: str) -> dict[str, Any]:
    if not isinstance(text, str):
        raise TypeError("Content to classify must be text")
    flags = {name: bool(pattern.search(text)) for name, pattern in DESCRIPTOR_PATTERNS.items()}
    rating = ("Adult" if flags["sexual_content_nudity"] else
              "Mature" if flags["violence_gore"] or flags["substance_use"] else
              "Teen" if flags["horror_psychological"] or flags["language"] or flags["moral_choices"] else
              "Everyone")
    return {"policy_version": CONTENT_POLICY_VERSION,
            "recommended_rating": rating, "descriptors": flags,
            "human_review_recommended": rating != "Everyone", "classifier": "heuristic-v3-creative-first"}


def hard_block_reason(text: str) -> str | None:
    if not isinstance(text, str):
        raise TypeError("Content to check must be text")
    for category, pattern in HARD_BLOCK_PATTERNS.items():
        if pattern.search(text):
            return category
    return None


def enforce_runtime_profile(text: str, profile: str = "mature") -> None:
    """All profiles allow mature fictional themes; none can disable hard blocks."""
    if profile not in {"teen", "mature", "adult"}:
        raise ValueError("Unknown content profile")
    reason = hard_block_reason(text)
    if reason:
        raise ValueError("Content policy hard block: " + reason)
