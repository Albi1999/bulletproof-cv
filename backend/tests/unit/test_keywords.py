from __future__ import annotations

import pytest

from bulletproof.keywords import compare, find_terms, load_terms, mentions


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("Services in Go and C++.", "Go", True),
        ("Go", "go", False),
        ("Our R&D team", "R", False),
        ("Statistics in R.", "R", True),
        ("C++ only", "C", False),
        ("multi-agent\nsystems", "multi-agent systems", True),
        ("JavaScript", "Java", False),
    ],
)
def test_mentions(text, term, expected):
    assert mentions(text, term) is expected


def test_aliases_map_to_one_name():
    assert find_terms("k8s and Postgres") == ["PostgreSQL", "Kubernetes"]


def test_the_term_list_has_no_duplicates():
    aliases = [a.casefold() for term in load_terms() for a in term]
    assert sorted({a for a in aliases if aliases.count(a) > 1}) == []


def test_compare_separates_what_can_be_added_from_gaps():
    report = compare("Python, Docker, Kafka and Rust", "Python", "Python Docker", "Kafka")
    assert report.coverage == 25
    assert (report.present, report.addable) == (["Python"], ["Docker"])
    assert (report.pending, report.gaps) == (["Kafka"], ["Rust"])


def test_an_ad_without_known_terms_has_no_coverage():
    assert compare("A friendly person", "Python", "", "").coverage == 0
