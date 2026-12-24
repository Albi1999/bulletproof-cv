"""Data model. Everything here is stored as plain YAML in the user's workspace."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")]
Language = Literal["en", "it"]  # see languages.py
SECTIONS = ("experience", "skills", "education", "certifications", "languages")


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Link(Model):
    label: str
    url: str | None = None


class Position(Model):
    """A job or a degree. These are fixed facts: tailoring never changes them."""

    id: Slug
    title: str
    organization: str
    location: str = ""
    start: str = ""
    end: str = ""


class Certification(Model):
    name: str
    issuer: str = ""
    date: str = ""
    badge: str = ""  # file in images/


class Profile(Model):
    name: str = "Your Name"
    photo: str = ""  # file in images/; each CV decides whether to show it
    contacts: list[Link] = []
    experience: list[Position] = []
    education: list[Position] = []
    certifications: list[Certification] = []
    languages: list[str] = []
    # The person's own wording of titles, places and so on: language -> original -> translation.
    translations: dict[str, dict[str, str]] = {}

    def position_ids(self) -> set[str]:
        return {p.id for p in [*self.experience, *self.education]}


class Translation(Model):
    """A claim in another language. It needs its own confirmation."""

    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    label: str = ""
    status: Literal["proposed", "confirmed"] = "proposed"
    questions: list[str] = []


class Fact(Model):
    """One claim. Only a person can move it from ``proposed`` to ``confirmed``."""

    id: Slug
    kind: Literal["bullet", "skill"] = "bullet"
    position: str | None = None  # id of a job or degree, bullets only
    label: str = ""  # skill group, e.g. "Backend"
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    tags: list[str] = []
    contribution: Literal["led", "built", "contributed", "unknown"] = "unknown"
    state: str = ""  # e.g. "in production", "in testing"
    status: Literal["proposed", "confirmed", "rejected"] = "proposed"
    source: str = ""  # file the claim comes from
    evidence: str = ""  # verbatim quote from the source
    questions: list[str] = []  # what the person should check before confirming
    confirmed_on: date | None = None
    translations: dict[str, Translation] = {}

    def speaks(self, language: str) -> bool:
        """English is the language of the archive; others need a confirmed translation."""
        translation = self.translations.get(language)
        return language == "en" or bool(translation and translation.status == "confirmed")

    def wording(self, language: str) -> tuple[str, str]:
        """Label and text, in English when there is no confirmed translation."""
        if language != "en" and self.speaks(language):
            return self.translations[language].label, self.translations[language].text
        return self.label, self.text


class Variant(Model):
    """A base CV: one honest angle on the same archive."""

    name: Slug
    title: str = ""
    language: Language = "en"
    template: str = "classic"
    show_photo: bool = False  # in some countries a photo counts against you
    show_badges: bool = True
    summary: str = ""
    sections: list[str] = list(SECTIONS)
    bullets: dict[str, list[str]] = {}  # position id -> ordered fact ids
    skills: list[str] = []

    def fact_ids(self) -> list[str]:
        return [i for ids in self.bullets.values() for i in ids] + self.skills


class Application(Variant):
    """A variant tailored to one job ad."""

    base: str
    rationale: str = ""
    gaps: list[str] = []  # requirements the archive cannot support
    status: Literal["draft", "approved"] = "draft"


class LLMConfig(Model):
    provider: Literal["none", "api", "command", "demo"] = "none"
    model: str = ""  # LiteLLM id: provider/model
    base_url: str = ""  # only for local models, gateways and other custom servers
    api_key_env: str = "BULLETPROOF_API_KEY"  # name of the variable, never the key
    command: list[str] = []
    timeout_seconds: int = 300


class Config(Model):
    llm: LLMConfig = LLMConfig()
    paper: Literal["a4", "us-letter"] = "a4"
    max_pages: int = Field(default=1, ge=1, le=3)
    max_swaps: int = Field(default=2, ge=0)
    coverage_warning: int = Field(default=70, ge=1, le=100)
