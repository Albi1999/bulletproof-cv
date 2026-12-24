"""PDF rendering with Typst, plus the checks an applicant tracking system would do."""

from __future__ import annotations

import json
import re
from importlib import resources

import typst

from bulletproof.documents import pdf_text
from bulletproof.models import Fact, Position, Profile, Variant


def document(profile: Profile, facts: list[Fact], cv: Variant, paper: str, draft: bool) -> dict:
    """The exact data the template receives. Values are inserted as text, never as markup."""
    by_id = {f.id: f for f in facts}

    def entry(position: Position) -> dict:
        ids = cv.bullets.get(position.id, [])
        return {
            **position.model_dump(),
            "bullets": [by_id[i].text for i in ids if i in by_id],
        }

    return {
        "name": profile.name,
        "contacts": [c.model_dump() for c in profile.contacts],
        "summary": cv.summary,
        "sections": cv.sections,
        "experience": [entry(p) for p in profile.experience],
        "education": [entry(p) for p in profile.education],
        "certifications": [c.model_dump() for c in profile.certifications],
        "languages": profile.languages,
        "skills": [
            {"label": by_id[i].label, "text": by_id[i].text} for i in cv.skills if i in by_id
        ],
        "paper": paper,
        "draft": draft,
    }


def _compile(data: dict, **options: object) -> bytes | list[bytes]:
    template = resources.files("bulletproof").joinpath("data/cv.typ").read_bytes()
    inputs = {"cv": json.dumps(data)}
    return typst.compile(template, sys_inputs=inputs, ignore_system_fonts=True, **options)


def to_pdf(data: dict) -> bytes:
    return _compile(data, format="pdf")


def to_images(data: dict) -> list[bytes]:
    """One PNG per page, for previews that work in every browser."""
    pages = _compile(data, format="png", ppi=130)
    return pages if isinstance(pages, list) else [pages]


def unreadable(data: dict, pdf: bytes) -> list[str]:
    """Texts that cannot be read back from the PDF, i.e. that a parser would miss."""

    def squash(text: str) -> str:
        return re.sub(r"\s+", "", text)

    found = squash(pdf_text(pdf))
    entries = [*data["experience"], *data["education"]]
    expected = [data["name"], data["summary"], *(s["text"] for s in data["skills"])]
    expected += [b for e in entries for b in e["bullets"]]
    return [text for text in expected if text and squash(text) not in found]
