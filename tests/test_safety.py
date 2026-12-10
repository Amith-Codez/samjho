"""The Safety Guard: every forbidden kind of sentence is caught; safe teaching text passes."""

from __future__ import annotations

import pytest
from app.core import glossary
from app.core.questions import GENERAL
from app.core.safety import (
    FALLBACK,
    RULES,
    Guard,
    points_to_care,
    rule_labels,
    split_sentences,
    violations,
)

UNSAFE = {
    "NO_DIAGNOSIS": [
        "You have anaemia.",
        "This indicates diabetes.",
        "You may be developing hypothyroidism.",
        "The diagnosis is clear.",
    ],
    "NO_MEDICINE": ["Take iron tablets every day.", "Start metformin.", "Use 500 mg twice daily."],
    "NO_TREATMENT": [
        "You should reduce sugar.",
        "You must stop eating fried food.",
        "We recommend a diet.",
    ],
    "NO_DISMISSAL": [
        "This is nothing to worry about.",
        "You can ignore this.",
        "You are healthy.",
        "There is no need to see a doctor.",
    ],
    "NO_ALARM": ["This level is dangerous.", "It could be life-threatening."],
    "NO_CERTAINTY": ["This definitely means trouble.", "It is 100% accurate."],
    "NO_PREDICTION": ["You will develop problems later.", "You are going to need care."],
}
SAFE = [
    "Haemoglobin is a protein in red blood cells that carries oxygen.",
    "Doctors use this test to check how well the kidneys filter blood.",
    "Your doctor can explain what this result means for you.",
    "Values outside a range are common and are not a diagnosis by themselves.",
]


@pytest.mark.parametrize(("rule", "sentence"), [(r, s) for r, ss in UNSAFE.items() for s in ss])
def test_every_unsafe_sentence_is_caught_by_its_rule(rule: str, sentence: str) -> None:
    assert rule in violations(sentence)


@pytest.mark.parametrize("sentence", SAFE)
def test_neutral_teaching_text_passes(sentence: str) -> None:
    assert violations(sentence) == []


def test_every_rule_has_examples() -> None:
    assert {r.id for r in RULES} == set(UNSAFE)
    assert len(rule_labels()) == len(RULES) + 1


def test_guard_removes_only_the_bad_sentences_and_counts() -> None:
    guard = Guard()
    text = "TSH is made by the pituitary gland. You have hypothyroidism. Take levothyroxine daily."
    assert guard.clean(text) == "TSH is made by the pituitary gland."
    assert (guard.checked, guard.removed) == (3, 2)
    assert guard.clean("You are healthy.") == FALLBACK


def test_curated_glossary_and_questions_pass_the_guard() -> None:
    texts = [t for e in glossary.entries() for t in (e.what, e.why)] + list(GENERAL)
    flagged = {t: violations(t) for t in texts if violations(t)}
    assert flagged == {}


def test_sentence_split_and_care_rule() -> None:
    assert split_sentences("One. Two? Three! चार। पाँच") == ["One.", "Two?", "Three!", "चार।", "पाँच"]
    assert points_to_care("Please talk to your doctor.")
    assert not points_to_care("All good.")
