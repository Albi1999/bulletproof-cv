"""Reads and writes the workspace: a folder of YAML and Markdown the user owns."""

from __future__ import annotations

import os
import re
import tempfile
from datetime import date
from importlib import resources
from pathlib import Path
from typing import TypeVar

import yaml
from pydantic import BaseModel, TypeAdapter, ValidationError

from bulletproof.models import Application, Config, Fact, Profile, Slug, Translation, Variant

M = TypeVar("M", bound=BaseModel)
SLUG = TypeAdapter(Slug)
FACTS = TypeAdapter(list[Fact])

GITIGNORE = """# Raw documents may be confidential: keep them out of version control.
context/
private_terms.txt
.env
"""
PRIVATE_TERMS = """# Words that must never reach a CV (client names, internal project names...).
# One per line. This file is ignored by git.
"""


class WorkspaceError(Exception):
    """A problem the user can fix; the message says how."""


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].strip("-") or "item"


def _write(path: Path, content: bytes) -> None:
    """Atomic write, so a crash never leaves a half-written archive."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _dump(data: object) -> bytes:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100).encode()


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    # -- lifecycle -----------------------------------------------------------

    @classmethod
    def open(cls, root: Path) -> Workspace:
        workspace = cls(root)
        if not (workspace.root / "config.yaml").is_file():
            raise WorkspaceError(f"{workspace.root} is not a workspace. Run: bulletproof init")
        return workspace

    @classmethod
    def create(cls, root: Path) -> Workspace:
        workspace = cls(root)
        if (workspace.root / "config.yaml").exists():
            raise WorkspaceError(f"{workspace.root} is already a workspace")
        for folder in ("context", "variants", "applications", "templates"):
            (workspace.root / folder).mkdir(parents=True, exist_ok=True)
        guide = resources.files("bulletproof").joinpath("data/AGENTS.md").read_text("utf-8")
        for name, text in {
            ".gitignore": GITIGNORE,
            "private_terms.txt": PRIVATE_TERMS,
            "AGENTS.md": guide,
            "CLAUDE.md": "@AGENTS.md\n",
        }.items():
            if not (workspace.root / name).exists():
                _write(workspace.root / name, text.encode())
        workspace.save_profile(Profile())
        workspace.save_facts([])
        workspace.save_config(Config())
        return workspace

    # -- YAML documents ------------------------------------------------------

    def _load(self, path: Path, model: type[M]) -> M:
        try:
            return model.model_validate(yaml.safe_load(path.read_text("utf-8")) or {})
        except FileNotFoundError:
            raise WorkspaceError(f"Not found: {path.relative_to(self.root)}") from None
        except (ValidationError, yaml.YAMLError) as exc:
            raise WorkspaceError(f"{path.relative_to(self.root)} is not valid: {exc}") from exc

    def _save(self, path: Path, model: BaseModel) -> None:
        _write(path, _dump(model.model_dump(mode="json")))

    def config(self) -> Config:
        return self._load(self.root / "config.yaml", Config)

    def save_config(self, config: Config) -> None:
        self._save(self.root / "config.yaml", config)

    def profile(self) -> Profile:
        return self._load(self.root / "profile.yaml", Profile)

    def save_profile(self, profile: Profile) -> None:
        self._save(self.root / "profile.yaml", profile)

    # -- facts ---------------------------------------------------------------

    def facts(self) -> list[Fact]:
        path = self.root / "facts.yaml"
        try:
            facts = FACTS.validate_python(yaml.safe_load(path.read_text("utf-8")) or [])
        except FileNotFoundError:
            return []
        except (ValidationError, yaml.YAMLError) as exc:
            raise WorkspaceError(f"facts.yaml is not valid: {exc}") from exc
        ids = [f.id for f in facts]
        if duplicates := sorted({i for i in ids if ids.count(i) > 1}):
            raise WorkspaceError(f"facts.yaml has duplicate ids: {', '.join(duplicates)}")
        return facts

    def save_facts(self, facts: list[Fact]) -> None:
        _write(self.root / "facts.yaml", _dump([f.model_dump(mode="json") for f in facts]))

    def add_proposals(self, proposals: list[Fact]) -> list[Fact]:
        """Append claims, always as ``proposed`` and never twice."""
        facts = self.facts()
        ids, texts = {f.id for f in facts}, {f.text.casefold() for f in facts}
        added = []
        for fact in proposals:
            if fact.text.casefold() in texts:
                continue
            new_id, n = fact.id, 2
            while new_id in ids:
                new_id, n = f"{fact.id[:74]}-{n}", n + 1
            fact = fact.model_copy(
                update={"id": new_id, "status": "proposed", "confirmed_on": None}
            )
            ids.add(new_id)
            texts.add(fact.text.casefold())
            added.append(fact)
        self.save_facts(facts + added)
        return added

    def set_status(self, fact_id: str, status: str) -> Fact:
        return self._update(fact_id, status=status)

    def edit_fact(self, fact_id: str, **changes: object) -> Fact:
        """Edit a claim. An edited claim must be confirmed again."""
        return self._update(fact_id, **changes, status="proposed")

    def _update(self, fact_id: str, **changes: object) -> Fact:
        facts = self.facts()
        for i, fact in enumerate(facts):
            if fact.id == fact_id:
                day = date.today() if changes.get("status") == "confirmed" else None
                updated = {**fact.model_dump(), **changes, "confirmed_on": day}
                if (updated["text"], updated["label"]) != (fact.text, fact.label):
                    updated["translations"] = {}  # they translate the old text
                facts[i] = Fact.model_validate(updated)
                self.save_facts(facts)
                return facts[i]
        raise WorkspaceError(f"No fact with id {fact_id!r}")

    def set_translation(self, fact_id: str, language: str, new: Translation | None) -> Fact:
        """Save or remove a translation. The claim itself does not change."""
        facts = self.facts()
        for fact in facts:
            if fact.id == fact_id:
                fact.translations.pop(language, None)
                if new:
                    fact.translations[language] = new
                self.save_facts(facts)
                return fact
        raise WorkspaceError(f"No fact with id {fact_id!r}")

    # -- context documents ---------------------------------------------------

    def context_files(self) -> list[Path]:
        folder = self.root / "context"
        if not folder.is_dir():
            return []
        return sorted(p for p in folder.iterdir() if p.is_file() and not p.name.startswith("."))

    def add_context(self, filename: str, content: bytes) -> Path:
        # Keep only the last component, whatever separator the client used.
        name = re.split(r"[\\/]", filename)[-1].lstrip(".").strip()
        if not name:
            raise WorkspaceError("The file needs a name")
        path = self.root / "context" / name
        _write(path, content)
        return path

    # -- variants and applications -------------------------------------------

    def _slug(self, value: str) -> str:
        try:
            return SLUG.validate_python(value)
        except ValidationError:
            raise WorkspaceError(
                f"{value!r} is not a valid name: use lowercase letters, digits and dashes"
            ) from None

    def variants(self) -> list[Variant]:
        return [self._load(p, Variant) for p in sorted((self.root / "variants").glob("*.yaml"))]

    def variant(self, name: str) -> Variant:
        return self._load(self.root / "variants" / f"{self._slug(name)}.yaml", Variant)

    def save_variant(self, variant: Variant) -> None:
        self._save(self.root / "variants" / f"{variant.name}.yaml", variant)

    def application_dir(self, name: str) -> Path:
        return self.root / "applications" / self._slug(name)

    def applications(self) -> list[Application]:
        found = sorted((self.root / "applications").glob("*/application.yaml"))
        return [self._load(p, Application) for p in found]

    def application(self, name: str) -> Application:
        return self._load(self.application_dir(name) / "application.yaml", Application)

    def save_application(self, application: Application) -> None:
        self._save(self.application_dir(application.name) / "application.yaml", application)

    def job_ad(self, name: str) -> str:
        path = self.application_dir(name) / "job.md"
        return path.read_text("utf-8") if path.is_file() else ""

    def save_job_ad(self, name: str, text: str) -> None:
        _write(self.application_dir(name) / "job.md", text.encode())

    def save_pdf(self, name: str, pdf: bytes, *, draft: bool) -> Path:
        path = self.application_dir(name) / ("draft.pdf" if draft else "cv.pdf")
        _write(path, pdf)
        return path

    def private_terms(self) -> list[str]:
        path = self.root / "private_terms.txt"
        if not path.is_file():
            return []
        lines = (line.strip() for line in path.read_text("utf-8").splitlines())
        return [line for line in lines if line and not line.startswith("#")]
