from __future__ import annotations

import io
import json
import tarfile

import pytest

from bulletproof import templates
from bulletproof.documents import pdf_text
from bulletproof.render import to_pdf
from bulletproof.templates import INCLUDED, TemplateError

START = """#import "@local/bulletproof:1.0.0": *
#show: marked
"""
GOOD = (INCLUDED / "classic.typ").read_text()
INCLUDED_NAMES = [p.stem for p in INCLUDED.glob("*.typ")]


class Scripted:
    def __init__(self, *codes: str) -> None:
        self.codes, self.prompts = list(codes), []

    def run(self, task) -> str:
        self.prompts.append(task.prompt)
        return json.dumps({"code": self.codes.pop(0)})


@pytest.mark.parametrize("name", INCLUDED_NAMES)
@pytest.mark.parametrize("language", ["en", "it"])
def test_included_templates_show_the_whole_cv_and_nothing_else(ws, name, language):
    code = templates.source(ws, name)
    assert templates.problems(code) == []
    text = pdf_text(to_pdf(templates.sample(language), code)).casefold()
    assert {"en": "experience", "it": "esperienza"}[language] in text


def test_included_templates_credit_their_source(ws):
    found = templates.available(ws)
    assert len(found) >= 4
    assert all(t.title and t.source.startswith("https://") and t.license for t in found)


@pytest.mark.parametrize(
    ("code", "problem"),
    [
        ("#let x = ", "The template failed"),
        (START + "= #cv.name", "This text is missing"),
        (GOOD + "\nExcellent communicator", "does not come from the CV: excellent, communicator"),
        (GOOD.replace("#show: marked", ""), "This text is missing: DRAFT"),
        (GOOD + '\n#read("/etc/hostname")', "The template failed"),
    ],
)
def test_a_template_that_misbehaves_is_refused(ws, code, problem):
    with pytest.raises(TemplateError, match=problem):
        templates.add(ws, "mine.typ", code)
    assert len(templates.available(ws)) == len(INCLUDED_NAMES)


def test_adding_your_own_template(ws):
    added = templates.add(ws, "My Look.typ", GOOD)
    assert (added.name, added.included) == ("my-look", False)
    assert templates.source(ws, "my-look") == GOOD
    with pytest.raises(TemplateError, match="already exists"):
        templates.add(ws, "classic", GOOD)
    with pytest.raises(TemplateError, match="no template named"):
        templates.source(ws, "../classic")


@pytest.fixture
def registry(monkeypatch):
    """A registry with one package, instead of the network."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, text in {
            "typst.toml": '[package]\nlicense = "MIT"\n',
            "README.md": "How to use it",
            "../escape.typ": "x",
        }.items():
            info = tarfile.TarInfo(name)
            info.size = len(text)
            archive.addfile(info, io.BytesIO(text.encode()))
    versions = [{"name": "nice-cv", "version": v} for v in ("0.9.0", "0.10.0", "0.2.0")]
    files = {
        "index.json": json.dumps(versions).encode(),
        "nice-cv-0.10.0.tar.gz": buffer.getvalue(),
    }
    monkeypatch.setattr(templates, "_download", lambda path: files[path])


def test_a_public_template_is_connected_and_checked(ws, registry):
    provider = Scripted(GOOD + '\n#import "@preview/other:1.0.0": x', GOOD + "\nInvented", GOOD)
    added = templates.adapt(ws, provider, "https://typst.app/universe/package/nice-cv/")
    assert added.source == "https://typst.app/universe/package/nice-cv"
    assert (added.license, added.included) == ("MIT", False)
    assert "How to use it" in provider.prompts[0] and "nice-cv:0.10.0" in provider.prompts[0]
    assert "Import not allowed: @preview/other:1.0.0" in provider.prompts[1]
    assert "invented" in provider.prompts[2]


def test_a_public_template_that_never_works_is_not_kept(ws, registry):
    with pytest.raises(TemplateError, match="could not connect"):
        templates.adapt(ws, Scripted("#x", "#x", "#x"), "nice-cv")
    with pytest.raises(TemplateError, match="Not in the Typst registry"):
        templates.adapt(ws, Scripted(), "ghost")
    with pytest.raises(TemplateError, match="Not in the Typst registry"):
        templates.adapt(ws, Scripted(), "nice-cv:9.9.9")
    with pytest.raises(TemplateError, match="Write the package as"):
        templates.adapt(ws, Scripted(), "https://github.com/someone/cv")
