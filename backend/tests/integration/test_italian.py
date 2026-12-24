from __future__ import annotations

import pytest

from bulletproof import engine, rules
from bulletproof.demo import JOB_AD, DemoProvider
from bulletproof.documents import pdf_text
from bulletproof.engine import EngineError
from bulletproof.models import Fact


def test_an_italian_cv_uses_only_confirmed_translations(ready):
    provider = DemoProvider()
    with pytest.raises(EngineError, match="Confirm some translations first"):
        engine.tailor(ready, provider, "acme", JOB_AD, "it")
    proposed = engine.translate(ready, provider, "it")
    assert len(proposed) == len(ready.facts())
    assert engine.translate(ready, provider, "it") == []
    with pytest.raises(EngineError, match="Confirm some translations first"):
        engine.base_from_archive(ready, "italiano", "it")

    for fact in proposed[1:]:
        engine.confirm_translation(ready, fact.id, "it")
    base = engine.base_from_archive(ready, "italiano", "it")
    assert proposed[0].id not in base.fact_ids()

    application = engine.tailor(ready, provider, "acme", JOB_AD, "it")
    assert (application.language, application.base) == ("it", "italiano")
    assert engine.approve(ready, "acme").final
    text = pdf_text((ready.application_dir("acme") / "cv.pdf").read_bytes())
    assert "Esperienza" in text and "Presente" in text and "Laurea magistrale" in text
    assert "Ridotta l'importazione notturna da 50 a 12 minuti." in text
    assert "Cut the nightly" not in text


def test_a_changed_fact_loses_its_translation(ready):
    fact = engine.translate(ready, DemoProvider(), "it")[0]
    engine.confirm_translation(ready, fact.id, "it")
    assert ready.edit_fact(fact.id, state="in production").speaks("it")
    assert not ready.edit_fact(fact.id, text="Something else.").translations
    with pytest.raises(EngineError):
        engine.confirm_translation(ready, fact.id, "it")


def test_a_translation_must_keep_numbers_and_names():
    fact = Fact(id="a", text="Cut the Kafka import by 1.5 hours.")
    assert rules.review_translation(fact, "Ridotto l'import Kafka di 1,5 ore.").questions == []
    assert rules.review_translation(fact, "Ridotto l'import Docker di 5 ore.").questions == [
        "Numbers differ from the original: 1.5, 5",
        "Skills differ from the original: Docker, Kafka",
    ]
