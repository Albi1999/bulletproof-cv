"""PDF rendering with Typst, plus the checks an applicant tracking system would do."""

from __future__ import annotations

import io
import json
import re
import tempfile
from importlib import resources
from pathlib import Path

import typst
from pypdf import PdfReader

from bulletproof.documents import pdf_text
from bulletproof.languages import COMMON, LABELS
from bulletproof.models import Fact, Position, Profile, Variant

DATA = Path(str(resources.files("bulletproof"))) / "data"
ENTRIES = ("experience", "education")


class RenderError(Exception):
    pass


def document(
    profile: Profile,
    facts: list[Fact],
    cv: Variant,
    paper: str,
    draft: bool,
    pictures: dict[str, bytes] | None = None,
) -> dict:
    """The exact data the template receives. Values are inserted as text, never as markup."""

    def picture(name: str, wanted: bool) -> list[int] | None:
        content = (pictures or {}).get(name) if wanted else None
        return list(content) if content else None  # Typst builds bytes from numbers

    by_id = {f.id: f for f in facts}
    phrases = COMMON.get(cv.language, {}) | profile.translations.get(cv.language, {})

    def say(text: str) -> str:
        return phrases.get(text) or text

    def words(fact_id: str) -> dict:
        label, text = by_id[fact_id].wording(cv.language)
        return {"label": label, "text": text}

    def entry(position: Position) -> dict:
        ids = cv.bullets.get(position.id, [])
        return {
            **{k: say(v) for k, v in position.model_dump().items()},
            "bullets": [words(i)["text"] for i in ids if i in by_id],
        }

    data = {
        "name": profile.name,
        "contacts": [c.model_dump() for c in profile.contacts],
        "summary": cv.summary,
        "experience": [entry(p) for p in profile.experience],
        "education": [entry(p) for p in profile.education],
        "certifications": [
            {k: say(v) for k, v in c.model_dump(exclude={"badge"}).items()}
            | {"badge": picture(c.badge, cv.show_badges)}
            for c in profile.certifications
        ],
        "languages": [say(text) for text in profile.languages],
        "skills": [words(i) for i in cv.skills if i in by_id],
        "language": cv.language,
        "labels": LABELS[cv.language],
        "paper": paper,
        "draft": draft,
        "photo": picture(profile.photo, cv.show_photo),
    }
    # Templates get only sections with content, so an empty title cannot appear.
    data["sections"] = [s for s in ("summary", *cv.sections) if data[s]]
    return data


def _compile(data: dict, template: str, **options: object) -> bytes | list[bytes]:
    # An empty root: a template can read its packages and the CV, and no file of the user's.
    with tempfile.TemporaryDirectory(prefix="bulletproof-") as root:
        try:
            return typst.compile(
                template.encode(),
                root=root,
                sys_inputs={"cv": json.dumps(data)},
                ignore_system_fonts=True,
                package_path=str(DATA / "packages"),
                **options,
            )
        except (typst.TypstError, RuntimeError) as exc:
            raise RenderError(f"The template failed: {str(exc)[:500]}") from exc


def to_pdf(data: dict, template: str) -> bytes:
    return _compile(data, template, format="pdf")


def to_images(data: dict, template: str) -> list[bytes]:
    """One PNG per page, for previews that work in every browser."""
    pages = _compile(data, template, format="png", ppi=130)
    return pages if isinstance(pages, list) else [pages]


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text).casefold()


def _shown(data: dict) -> list[str]:
    """Every text the PDF must contain."""
    texts = [data["name"], *(c["label"] for c in data["contacts"])]
    for section in data["sections"]:
        texts.append(data["labels"][section])
        if section == "summary":
            texts.append(data["summary"])
        elif section == "languages":
            texts += data["languages"]
        else:
            for item in data[section]:
                bullets = item.get("bullets", [])
                texts += [
                    v for k, v in item.items() if k not in ("id", "bullets", "badge")
                ] + bullets
    if data["draft"]:
        texts.append(data["labels"]["draft"])
    return [text for text in texts if text]


def unreadable(data: dict, pdf: bytes) -> list[str]:
    """Texts that cannot be read back from the PDF, i.e. that a parser would miss."""
    found = _squash(pdf_text(pdf))
    return [text for text in _shown(data) if _squash(text) not in found]


def missing_pictures(data: dict, pdf: bytes) -> bool:
    badges = data["certifications"] if "certifications" in data["sections"] else []
    wanted = {bytes(p) for p in (data["photo"], *(c["badge"] for c in badges)) if p}
    if not wanted:
        return False
    return sum(len(page.images) for page in PdfReader(io.BytesIO(pdf)).pages) < len(wanted)


def foreign_text(data: dict, pdf: bytes) -> list[str]:
    """Words in the PDF that are not in the CV, so that a template cannot add a claim."""
    texts = _shown(data)
    known = {word for text in texts for word in re.findall(r"\w+", text.casefold())}
    joined = "".join(_squash(text) for text in texts)
    words = dict.fromkeys(re.findall(r"\w+", pdf_text(pdf).casefold()))
    # Text extraction may join or split words, so longer pieces of the CV are fine too.
    return [w for w in words if w not in known and not (len(w) > 3 and w in joined)]
