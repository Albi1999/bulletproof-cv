from __future__ import annotations

import json

import pytest

from bulletproof import engine
from bulletproof.demo import JOB_AD, DemoProvider
from bulletproof.documents import pdf_text
from bulletproof.models import Variant
from bulletproof.workspace import WorkspaceError


class Fixed:
    """A model that always gives the same answer."""

    def __init__(self, answer: dict) -> None:
        self.answer, self.prompts = json.dumps(answer), []

    def run(self, task) -> str:
        self.prompts.append(task.prompt)
        return self.answer


def text_of(path) -> str:
    return pdf_text(path.read_bytes())


def test_extract_drops_the_invented_claim(ws):
    report = engine.extract(ws, DemoProvider())
    assert report.dropped == ["Increased revenue by 300%."]
    assert len(report.added) == 6
    assert {f.status for f in ws.facts()} == {"proposed"}
    assert engine.extract(ws, DemoProvider()).added == []


def test_extract_skips_unreadable_files(ws):
    ws.add_context("broken.pdf", b"not a pdf")
    assert "broken.pdf" in engine.extract(ws, DemoProvider()).skipped[0]


def test_from_job_ad_to_final_pdf(ready):
    application = engine.tailor(ready, DemoProvider(), "acme", JOB_AD)
    assert application.gaps == ["Kafka", "Terraform"]

    folder = ready.application_dir("acme")
    _, report = engine.build(ready, application)
    assert (report.pages, report.final) == (1, False)
    assert set(report.keywords.gaps) == {"Kafka", "Terraform"}
    assert "DRAFT" in text_of(folder / "draft.pdf")
    assert not (folder / "cv.pdf").exists()

    assert engine.approve(ready, "acme").final
    text = text_of(folder / "cv.pdf")
    assert "DRAFT" not in text
    assert "Led the redesign of the shipment tracking API" in text
    assert text.index("Experience") < text.index("Skills") < text.index("Education")


def test_revoking_a_fact_blocks_the_cv_that_uses_it(ready):
    engine.tailor(ready, DemoProvider(), "acme", JOB_AD)
    engine.approve(ready, "acme")
    ready.edit_fact(ready.facts()[0].id, text="Something new.")
    with pytest.raises(engine.EngineError, match="only confirmed"):
        engine.build(ready, ready.application("acme"))


def test_a_private_term_added_later_removes_the_final_pdf(ready):
    engine.tailor(ready, DemoProvider(), "acme", JOB_AD)
    engine.approve(ready, "acme")
    (ready.root / "private_terms.txt").write_text("runbooks\n")
    _, report = engine.build(ready, ready.application("acme"))
    assert not report.final
    assert not (ready.application_dir("acme") / "cv.pdf").exists()


def test_a_model_that_breaks_the_rules_is_stopped(ready):
    provider = Fixed({"base": "general", "summary": "Kafka expert with 20 years."})
    with pytest.raises(engine.EngineError, match="broke the rules twice"):
        engine.tailor(ready, provider, "acme", JOB_AD)
    assert "Kafka" in provider.prompts[1].split("Fix these problems")[1]
    assert ready.applications() == []


def test_too_many_pages_is_an_error(ready):
    profile = ready.profile()
    job = profile.experience[0]
    profile.experience += [job.model_copy(update={"id": f"job-{i}"}) for i in range(40)]
    ready.save_profile(profile)
    _, report = engine.build(ready, ready.variant("general"))
    assert "too_long" in {i.code for i in report.issues}


def test_text_is_never_read_as_markup(ready):
    nasty = 'Used #eval("1") and *stars* at 50% of $cost$ \\ <tag>.'
    fact = ready.facts()[0]
    ready.edit_fact(fact.id, text=nasty)
    ready.set_status(fact.id, "confirmed")
    pdf, report = engine.build(ready, ready.variant("general"))
    assert "unreadable" not in {i.code for i in report.issues}
    assert '#eval("1") and *stars*' in " ".join(pdf_text(pdf).split())


def test_saving_an_edited_application_needs_a_new_approval(ready):
    engine.tailor(ready, DemoProvider(), "acme", JOB_AD)
    engine.approve(ready, "acme")
    engine.save_selection(ready, ready.application("acme"))
    assert ready.application("acme").status == "draft"
    assert not (ready.application_dir("acme") / "cv.pdf").exists()
    with pytest.raises(WorkspaceError, match="ghost"):
        engine.save_selection(ready, Variant(name="general", skills=["ghost"]))


def test_helpful_errors_before_there_is_anything_to_work_with(ws):
    with pytest.raises(engine.EngineError, match="base CV"):
        engine.tailor(ws, DemoProvider(), "acme", JOB_AD)
    with pytest.raises(engine.EngineError, match="Confirm"):
        engine.base_from_archive(ws)
    with pytest.raises(engine.EngineError, match="empty"):
        engine.tailor(ws, DemoProvider(), "acme", " ")
