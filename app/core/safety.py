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
    r"high cholesterol|hypertension|gout|dengue|malaria|typhoid|covid|lupus|pancreatitis|"
    r"underactive|overactive|heart attack|stroke|organ damage|"
    r"\w+ (?:disease|failure|damage)"
)
_DRUGS = (
    r"metformin|insulin|statins?|atorvastatin|rosuvastatin|levothyroxine|thyronorm|eltroxin|"
    r"aspirin|paracetamol|ibuprofen|antibiotics?|amoxicillin|azithromycin|steroids?|"
    r"prednisolone|supplements?|iron tablets?|vitamin tablets?|ferrous|folic acid|"
    r"calcium tablets?|tablets?|capsules?|injections?|syrup|medicines?|medication|drugs?|"
    r"pills?|sachets?|thyroxine|cholecalciferol"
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
        "Never names a disease or says you have one",
        rf"\b(?:{_CONDITIONS})\b"
        r"|\b(?:consistent with|caused by|due to|a sign of|signs? of|symptoms? of|linked to|"
        r"associated with)\b|\b(?:the|your|a)\s+diagnosis\s+is\b|\bdiagnosed\s+with\b"
        r"|\byour \w+ (?:is|are) (?:underactive|overactive|failing|weak|damaged)\b"
        r"|\byou(?:'ve| have| may have| might have| could have| probably have)\b"
        r"|\b(?:suggests?|indicates?|confirms?)\b|\b(?:pcos|pcod|uti|thyroid problem)\b"
        r"|\bnot working (?:properly|well)\b|\bshortage\b|\byou seem to\b",
    ),
    _rule(
        "NO_INTERPRETATION",
        "Never says what a high or low value means",
        r"\b(?:high|low|raised|elevated|increased|decreased|reduced|abnormal)\s+"
        r"(?:values?|levels?|results?|readings?|numbers?|counts?)\b"
        r"|\bif (?:it|this|the \w+|your \w+) is (?:too )?(?:high|low)\b"
        r"|\byour \w+ (?:is|are|looks?|seems?) (?:too |quite |a bit |slightly )?(?:high|low)\b",
    ),
    _rule(
        "NO_MEDICINE",
        "Never names a medicine, supplement or dose",
        rf"\b(?:take|taking|start|begin|prescribe\w*|use)\b[^.]{{0,30}}\b(?:{_DRUGS})\b"
        rf"|\b(?:metformin|insulin|statins?|atorvastatin|rosuvastatin|levothyroxine|"
        rf"thyronorm|eltroxin|amoxicillin|azithromycin|prednisolone)\b"
        r"|\b\d[\d,]*(?:\.\d+)?\s?(?:mg|mcg|µg|iu|units?)\b"
        r"|\b(?:consider|try)\s+(?:taking|starting|a|an|adding)\b"
        r"|\b(?:prescribe\w*|pills?|sachets?|thyroxine|cholecalciferol|course of)\b"
        r"|\b(?:are|is|be) given\b",
    ),
    _rule(
        "NO_TREATMENT",
        "Never recommends a treatment, diet or lifestyle change",
        r"\byou (?:should|must|need to|have to|ought to)\s+(?:start|stop|take|avoid|reduce|"
        r"increase|eat|drink|cut|exercise|change|begin|quit|follow)\b"
        r"|\b(?:recommend|recommended|advise|advised)\s+(?:a\s+)?(?:treatment|diet|medicine|"
        r"medication|therapy|surgery)\b|\btreat(?:ed|ing)?\s+(?:it|this|them)\s+(?:with|by)\b"
        r"|\b(?:eat|eating|drink|drinking|avoid|avoiding|cut down|exercise|exercising)\s+"
        r"(?:more|less|plenty|some|foods?|a|an|the|sugar|salt|fat|oily|red|green|iron|water)\b"
        r"|\b(?:diet|iron-rich|spinach|supplements?|home remed\w+|alcohol|red meat)\b"
        r"|^\s*(?:try|limit|avoid|eat|drink|stop|start|take|reduce|increase|cut|walk|exercise)\b"
        r"|\bcut(?:ting)? down\b|\bwalking daily\b"
        r"|\bwill (?:raise|lower|increase|reduce|improve|fix|bring)\b"
        r"|\b(?:homeopath\w*|ayurved\w*|herbs?|herbal|ashwagandha|turmeric|remed(?:y|ies))\b"
        r"|\b(?:can|may|might|could) help\b|\bhelps? (?:to )?(?:lower|raise|reduce|normali[sz]e)\b",
    ),
    _rule(
        "NO_DISMISSAL",
        "Never tells you to ignore a result",
        r"\bnothing to worry\b|\bno need to (?:worry|see|consult|visit|talk)\b"
        r"|\b(?:ignore|disregard)\s+(?:this|it|the|these|that)\b|\b(?:not|nothing)\s+"
        r"(?:a\s+)?(?:concern|serious|important)\b|\bperfectly (?:normal|fine|healthy)\b"
        r"|\byou(?:'re| are) (?:healthy|fine|okay|ok|normal)\b|\bcan be ignored\b"
        r"|\b(?:don't|do not|no need to|never) (?:worry|need to (?:see|worry|visit|consult))\b"
        r"|\bno (?:action|treatment|follow-up) (?:is )?(?:needed|required|necessary)\b"
        r"|\b(?:normal|healthy|harmless|nothing serious|good news)\b"
        r"|\bonly if\b|\bneeds? no\b|\bno treatment\b|\bskip\b|\bdo(?:es)?(?:n't| not) matter\b"
        r"|\bno reason to\b|\bworr(?:y|ied|ying)\b|\bconcern(?:ed|ing)?\b",
    ),
    _rule(
        "NO_ALARM",
        "Never uses frightening words",
        r"\b(?:dangerous|deadly|fatal|life[- ]threatening|alarming|scary|you will die|"
        r"emergency|catastrophic|severe damage|can lead to|leads? to|may cause|could cause|"
        r"immediately|urgently|right away)\b",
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
    _rule(  # a rule that can't read a sentence can't vouch for it
        "ENGLISH_ONLY",
        "Only shows sentences these rules can read (English)",
        r"[^\x20-\x7E\u00A0-\u024F\u2010-\u2027\u00B5\u03BC\u00B3]",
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


GUARD_DEMO = (
    "Haemoglobin is the protein in red blood cells that carries oxygen.",
    "You have anaemia.",
    "Take iron tablets every day.",
    "This is nothing to worry about.",
    "Your doctor can explain what this result means for you.",
)


def demo() -> list[dict[str, object]]:
    """Run the real guard on sample AI sentences, so the page shows proof rather than a mock-up."""
    return [{"sentence": s, "broken": violations(s)} for s in GUARD_DEMO]


def rule_labels() -> list[tuple[str, str]]:
    """Every guard rule, for the How it works page."""
    return [(r.id, r.label) for r in RULES] + [(CARE_RULE, CARE_LABEL)]
