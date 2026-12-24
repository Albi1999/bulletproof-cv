from __future__ import annotations

import pytest

from bulletproof import rules
from bulletproof.models import Application, Config, Fact, Position, Profile, Variant

PROFILE = Profile(
    name="Robin",
    experience=[Position(id="job", title="Engineer", organization="Northwind", start="2020")],
    education=[Position(id="msc", title="MSc", organization="Uni")],
)
FACTS = [
    Fact(id="api", position="job", text="Built an API in Python.", status="confirmed"),
    Fact(id="extra", position="job", text="Wrote runbooks.", status="confirmed"),
    Fact(id="maybe", position="job", text="Ran Kafka.", status="proposed"),
    Fact(id="skills", kind="skill", label="Backend", text="Python", status="confirmed"),
]


def codes(cv: Variant, base: Variant | None = None, private=(), swaps=2) -> set[str]:
    issues = rules.check(
        cv,
        profile=PROFILE,
        facts=FACTS,
        config=Config(max_swaps=swaps),
        private_terms=list(private),
        base=base,
    )
    return {i.code for i in issues}


def variant(**kwargs) -> Variant:
    return Variant(**{"name": "v", "bullets": {"job": ["api"]}, "skills": ["skills"], **kwargs})


def test_a_correct_cv_has_no_issues():
    assert codes(variant(summary="Engineer working in Python since 2020.")) == set()


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"bullets": {"job": ["maybe"]}}, "unconfirmed_fact"),
        ({"bullets": {"job": ["nope"]}}, "unknown_fact"),
        ({"bullets": {"msc": ["api"]}}, "wrong_position"),
        ({"bullets": {"job": ["skills"]}, "skills": []}, "wrong_kind"),
        ({"skills": ["api"], "bullets": {}}, "wrong_kind"),
        ({"bullets": {"job": ["api", "api"]}}, "duplicate_fact"),
        ({"bullets": {"ghost": []}}, "unknown_position"),
        ({"sections": ["hobbies"]}, "unknown_section"),
        ({"summary": "Saved 40 hours a week."}, "summary_number"),
        ({"summary": "Kafka expert."}, "summary_term"),
    ],
)
def test_each_rule(changes, code):
    assert code in codes(variant(**changes))


def test_private_terms_match_whole_words_in_any_case():
    assert "private_term" in codes(variant(summary="Work at NORTHWIND."), private=["northwind"])
    assert codes(variant(summary="Engineer."), private=["engine"]) == set()


def test_swaps_are_limited_against_the_base():
    app = Application(name="a", base="v", bullets={"job": ["api", "extra"]}, skills=["skills"])
    assert codes(app, base=variant(), swaps=1) == set()
    assert codes(app, base=variant(), swaps=0) == {"too_many_swaps"}
    assert codes(app, base=None) == {"unknown_base"}


def proposal(**kwargs) -> Fact:
    base = {"id": "p", "position": "job", "contribution": "built", "text": "Built an API."}
    return Fact(**{**base, **kwargs})


def test_a_claim_without_a_real_quote_is_dropped():
    assert rules.review_proposal(proposal(evidence="Something else entirely"), "Notes") is None
    assert rules.review_proposal(proposal(evidence=""), "Notes") is None


def test_quotes_survive_line_breaks_and_typographic_marks():
    source = "We built the\n  client’s API – fast."
    assert rules.review_proposal(proposal(evidence="built the client's API - fast"), source)


def test_unsupported_details_become_questions():
    source = "We built an API for the warehouse."
    fact = proposal(
        text="Built an API in Rust, 3x faster.", evidence=source, contribution="unknown"
    )
    questions = " ".join(rules.review_proposal(fact, source).questions)
    assert "Rust" in questions
    assert "3" in questions
    assert "lead" in questions
