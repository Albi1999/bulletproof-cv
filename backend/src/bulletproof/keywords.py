"""Keyword overlap between a job ad and a CV, from a curated term list. No model involved."""

from __future__ import annotations

import re
from functools import lru_cache
from importlib import resources

from pydantic import BaseModel


class KeywordReport(BaseModel):
    coverage: int  # percent of the ad's known terms found in the CV
    present: list[str] = []
    addable: list[str] = []  # missing from the CV, backed by a confirmed fact
    pending: list[str] = []  # backed only by a claim nobody confirmed yet
    gaps: list[str] = []  # not in the archive: must not be written


@lru_cache
def load_terms() -> tuple[tuple[str, ...], ...]:
    text = resources.files("bulletproof").joinpath("data/terms.txt").read_text("utf-8")
    lines = (line for line in text.splitlines() if line.strip() and not line.startswith("#"))
    return tuple(tuple(alias.strip() for alias in line.split("|")) for line in lines)


def mentions(text: str, term: str) -> bool:
    """Whole-term match. Terms of up to three characters are case sensitive (Go, R, Git)."""
    pattern = r"\s+".join(re.escape(word) for word in term.split())
    flags = 0 if len(term) <= 3 else re.IGNORECASE
    return re.search(rf"(?<![\w&]){pattern}(?![\w&+#])", text, flags) is not None


def find_terms(text: str) -> list[str]:
    return [t[0] for t in load_terms() if any(mentions(text, alias) for alias in t)]


def compare(job_ad: str, cv: str, confirmed: str, proposed: str) -> KeywordReport:
    asked = find_terms(job_ad)
    in_cv, in_archive, in_proposals = (set(find_terms(t)) for t in (cv, confirmed, proposed))
    report = KeywordReport(coverage=0)
    for term in asked:
        if term in in_cv:
            report.present.append(term)
        elif term in in_archive:
            report.addable.append(term)
        elif term in in_proposals:
            report.pending.append(term)
        else:
            report.gaps.append(term)
    if asked:
        report.coverage = round(100 * len(report.present) / len(asked))
    return report
