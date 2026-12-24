"""The rules that keep a CV honest. Plain code: no model can talk its way past them."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from bulletproof.keywords import find_terms
from bulletproof.models import (
    SECTIONS,
    Application,
    Config,
    Fact,
    Profile,
    Translation,
    Variant,
)

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


class Issue(BaseModel):
    level: Literal["error", "warning"]
    code: str
    message: str


def normalize(text: str) -> str:
    text = text.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-"}))
    return re.sub(r"\s+", " ", text).strip().casefold()


def numbers(text: str) -> set[str]:
    return set(NUMBER.findall(text))


def quote_in_source(quote: str, source: str) -> bool:
    return len(normalize(quote)) >= 8 and normalize(quote) in normalize(source)


def review_proposal(fact: Fact, source: str) -> Fact | None:
    """Drop a claim whose quote is not in the source; question what the quote does not say."""
    if not quote_in_source(fact.evidence, source):
        return None
    questions = list(fact.questions)
    if extra := sorted(numbers(fact.text) - numbers(fact.evidence)):
        questions.insert(0, f"Not in the quoted source: {', '.join(extra)}. Is it correct?")
    if extra := sorted(set(find_terms(fact.text)) - set(find_terms(fact.evidence))):
        questions.insert(0, f"Not in the quoted source: {', '.join(extra)}. Did you use it?")
    if fact.kind == "bullet" and fact.contribution == "unknown":
        questions.append("Did you lead this, build it, or contribute to it?")
    if fact.kind == "bullet" and not fact.position:
        questions.append("Which job or degree does this belong to?")
    return fact.model_copy(update={"questions": questions})


def review_translation(fact: Fact, text: str, label: str = "") -> Translation:
    """A translation must keep the numbers and the names of the original."""

    def figures(value: str) -> set[str]:
        return {n.replace(",", ".") for n in numbers(value)}

    original, new = f"{fact.label} {fact.text}", f"{label} {text}"
    questions = []
    if changed := sorted(figures(original) ^ figures(new)):
        questions.append(f"Numbers differ from the original: {', '.join(changed)}")
    if changed := sorted(set(find_terms(original)) ^ set(find_terms(new))):
        questions.append(f"Skills differ from the original: {', '.join(changed)}")
    return Translation(text=text, label=label, questions=questions)


def archive_text(facts: list[Fact], profile: Profile) -> str:
    """Everything a CV may say: confirmed claims plus the fixed facts."""
    positions = [
        f"{p.title} {p.organization} {p.start} {p.end}"
        for p in [*profile.experience, *profile.education]
    ]
    certifications = [f"{c.name} {c.issuer} {c.date}" for c in profile.certifications]
    confirmed = [f for f in facts if f.status == "confirmed"]
    claims = [f"{f.label} {f.text} {f.state}" for f in confirmed]
    claims += [f"{t.label} {t.text}" for f in confirmed for t in f.translations.values()]
    return "\n".join([*claims, *positions, *certifications, *profile.languages])


def rendered_text(profile: Profile, facts: list[Fact], cv: Variant) -> str:
    chosen = set(cv.fact_ids())
    return "\n".join(
        [
            profile.name,
            *(link.label for link in profile.contacts),
            cv.summary,
            *(" ".join(f.wording(cv.language)) for f in facts if f.id in chosen),
            *profile.translations.get(cv.language, {}).values(),
            *(
                f"{p.title} {p.organization} {p.location}"
                for p in [*profile.experience, *profile.education]
            ),
            *(f"{c.name} {c.issuer}" for c in profile.certifications),
            *profile.languages,
        ]
    )


def check(
    cv: Variant,
    *,
    profile: Profile,
    facts: list[Fact],
    config: Config,
    private_terms: list[str],
    base: Variant | None = None,
) -> list[Issue]:
    issues: list[Issue] = []

    def error(code: str, message: str) -> None:
        issues.append(Issue(level="error", code=code, message=message))

    by_id = {f.id: f for f in facts}
    placed = [(pos, i) for pos, ids in cv.bullets.items() for i in ids]
    for position, fact_id in [*placed, *((None, i) for i in cv.skills)]:
        fact = by_id.get(fact_id)
        if fact is None:
            error("unknown_fact", f"{fact_id} is not in the archive")
            continue
        if fact.status != "confirmed":
            error("unconfirmed_fact", f"{fact_id} is {fact.status}: only confirmed facts go in")
        elif not fact.speaks(cv.language):
            error("not_translated", f"{fact_id} has no confirmed translation")
        if fact.kind != ("skill" if position is None else "bullet"):
            error("wrong_kind", f"{fact_id} is a {fact.kind} and cannot be used there")
        elif position is not None and fact.position != position:
            error("wrong_position", f"{fact_id} belongs to {fact.position}, not {position}")

    ids = cv.fact_ids()
    for fact_id in sorted({i for i in ids if ids.count(i) > 1}):
        error("duplicate_fact", f"{fact_id} is used more than once")
    for position in cv.bullets.keys() - profile.position_ids():
        error("unknown_position", f"{position} is not a job or degree in the profile")
    for section in cv.sections:
        if section not in SECTIONS:
            error("unknown_section", f"{section} is not a section ({', '.join(SECTIONS)})")

    if cv.summary:
        archive = archive_text(facts, profile)
        if extra := sorted(numbers(cv.summary) - numbers(archive)):
            error("summary_number", f"The summary has numbers no fact backs: {', '.join(extra)}")
        if extra := sorted(set(find_terms(cv.summary)) - set(find_terms(archive))):
            error("summary_term", f"The summary names skills no fact backs: {', '.join(extra)}")

    text = normalize(rendered_text(profile, facts, cv))
    for term in private_terms:
        if re.search(rf"(?<!\w){re.escape(normalize(term))}(?!\w)", text):
            error("private_term", f"Contains the private term {term!r}")

    if isinstance(cv, Application):
        if base is None:
            error("unknown_base", f"The base CV {cv.base!r} does not exist")
        else:
            added = [i for i in ids if i not in set(base.fact_ids())]
            if len(added) > config.max_swaps:
                error(
                    "too_many_swaps",
                    f"{len(added)} facts are not in the base CV (limit {config.max_swaps}): "
                    f"{', '.join(added)}",
                )
    return issues


def has_errors(issues: list[Issue]) -> bool:
    return any(i.level == "error" for i in issues)
