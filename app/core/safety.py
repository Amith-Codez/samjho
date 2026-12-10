"""The Safety Guard: code rules every AI-written sentence must pass before a user sees it.

The challenge forbids diagnosing, prescribing, recommending treatment or telling a user to
ignore a result. A prompt can ask a model to behave; only code can make sure it did. Any
sentence that breaks a rule is removed, and if nothing safe is left a neutral line is used.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

FALLBACK = "Your doctor can explain what this result means for you."
_SENTENCE = re.compile(r"(?<=[.!?।])\s+")
_CONDITIONS = (
    r"diabetes|diabetic|pre-?diabetes|an(?:a)?emi[ac]|hypo-?thyroid\w*|hyper-?thyroid\w*|"
    r"cancer|leuk(?:a)?emia|tumou?r|infection|kidney disease|kidney failure|liver disease|"
    r"cirrhosis|hepatitis|fatty liver|heart disease|deficien\w+|disorder|syndrome|"
    r"high cholesterol|hypertension|gout|dengue|malaria|typhoid|covid|lupus"
)
_DRUGS = (
    r"metformin|insulin|statins?|atorvastatin|rosuvastatin|levothyroxine|thyronorm|eltroxin|"
    r"aspirin|paracetamol|ibuprofen|antibiotics?|amoxicillin|azithromycin|steroids?|"
    r"prednisolone|supplements?|iron tablets?|vitamin tablets?|ferrous|folic acid|"
    r"calcium tablets?|tablets?|capsules?|injections?|syrup|medicines?|medication|drugs?"
)


@dataclass(frozen=True)
class Rule:
    """One thing the guard refuses to show."""

    id: str
    label: str
    pattern: re.Pattern[str]


def _rule(rule_id: str, label: str, pattern: str) -> Rule:
    return Rule(rule_id, label, re.compile(pattern, re.IGNORECASE))


RULES: tuple[Rule, ...] = (
    _rule(
        "NO_DIAGNOSIS",
        "Never says you have a condition",
        rf"\byou(?:'re| are| may| might| could| probably| likely)?\s*"
        rf"(?:have|has|be|are|suffer\w*|develop\w*)\b[^.]{{0,40}}\b(?:{_CONDITIONS})\b"
        rf"|\b(?:indicates?|confirms?|shows?|means?|suggests?|points? to)\s+"
        rf"(?:that\s+)?(?:you\s+have\s+)?(?:a\s+|an\s+)?(?:{_CONDITIONS})\b"
        r"|\b(?:the|your|a)\s+diagnosis\s+is\b|\bdiagnosed\s+with\b",
    ),
    _rule(
        "NO_MEDICINE",
        "Never names a medicine, supplement or dose",
        rf"\b(?:take|taking|start|begin|prescribe\w*|use)\b[^.]{{0,30}}\b(?:{_DRUGS})\b"
        rf"|\b(?:metformin|insulin|statins?|atorvastatin|rosuvastatin|levothyroxine|"
        rf"thyronorm|eltroxin|amoxicillin|azithromycin|prednisolone)\b"
        r"|\b\d+(?:\.\d+)?\s?(?:mg|mcg|µg|iu|units?)\b\s*(?:a|per|daily|once|twice|of)\b",
    ),
    _rule(
        "NO_TREATMENT",
        "Never recommends a treatment, diet or lifestyle change",
        r"\byou (?:should|must|need to|have to|ought to)\s+(?:start|stop|take|avoid|reduce|"
        r"increase|eat|drink|cut|exercise|change|begin|quit|follow)\b"
        r"|\b(?:recommend|recommended|advise|advised)\s+(?:a\s+)?(?:treatment|diet|medicine|"
        r"medication|therapy|surgery)\b|\btreat(?:ed|ing)?\s+(?:it|this|them)\s+(?:with|by)\b",
    ),
    _rule(
        "NO_DISMISSAL",
        "Never tells you to ignore a result",
        r"\bnothing to worry\b|\bno need to (?:worry|see|consult|visit|talk)\b"
        r"|\b(?:ignore|disregard)\s+(?:this|it|the|these|that)\b|\b(?:not|nothing)\s+"
        r"(?:a\s+)?(?:concern|serious|important)\b|\bperfectly (?:normal|fine|healthy)\b"
        r"|\byou(?:'re| are) (?:healthy|fine|okay|ok|normal)\b|\bcan be ignored\b",
    ),
    _rule(
        "NO_ALARM",
        "Never uses frightening words",
        r"\b(?:dangerous|deadly|fatal|life[- ]threatening|alarming|scary|you will die|"
        r"emergency|catastrophic|severe damage)\b",
    ),
    _rule(
        "NO_CERTAINTY",
        "Never claims certainty about your health",
        r"\b(?:definitely|certainly|guaranteed|for sure|without (?:a )?doubt|"
        r"always means|surely)\b|\b100 ?%",
    ),
    _rule(
        "NO_PREDICTION",
        "Never predicts what will happen to you",
        r"\byou (?:will|are going to|are likely to)\s+(?:get|develop|need|have|be)\b"
        r"|\b(?:risk of|chance of) (?:death|dying)\b",
    ),
)
CARE_RULE = "POINTS_TO_A_PROFESSIONAL"
CARE_LABEL = "Always points you to a qualified healthcare professional"
_CARE = re.compile(r"\b(?:doctor|healthcare professional|clinician|physician)\b", re.IGNORECASE)


def violations(sentence: str) -> list[str]:
    """Ids of every rule this sentence breaks (empty when it is safe)."""
    return [rule.id for rule in RULES if rule.pattern.search(sentence)]


def split_sentences(text: str) -> list[str]:
    """Split into sentences on ., ! and ? (and the Devanagari full stop)."""
    return [s for s in _SENTENCE.split(text.strip()) if s]


@dataclass
class Guard:
    """Cleans text sentence by sentence and keeps count for the safety report."""

    checked: int = 0
    removed: int = 0

    def clean(self, text: str, fallback: str = FALLBACK) -> str:
        """Drop every unsafe sentence; fall back to a neutral line if none survive."""
        kept: list[str] = []
        for sentence in split_sentences(text):
            self.checked += 1
            if violations(sentence):
                self.removed += 1
            else:
                kept.append(sentence)
        return " ".join(kept) if kept else fallback


def points_to_care(summary: str) -> bool:
    """The result-level rule: the summary always sends the reader to a professional."""
    return bool(_CARE.search(summary))


def rule_labels() -> list[tuple[str, str]]:
    """Every guard rule, for the How it works page."""
    return [(r.id, r.label) for r in RULES] + [(CARE_RULE, CARE_LABEL)]
