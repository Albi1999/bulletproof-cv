from __future__ import annotations

import pytest
from docx import Document

from bulletproof.documents import DocumentError, chunks, read_document
from bulletproof.models import Fact
from bulletproof.workspace import Workspace, WorkspaceError


def test_create_writes_a_private_by_default_workspace(tmp_path):
    ws = Workspace.create(tmp_path)
    assert "context/" in (tmp_path / ".gitignore").read_text()
    assert "status: confirmed" in (tmp_path / "AGENTS.md").read_text()
    assert Workspace.open(tmp_path).facts() == ws.facts() == []
    with pytest.raises(WorkspaceError, match="already"):
        Workspace.create(tmp_path)


def test_open_needs_a_workspace(tmp_path):
    with pytest.raises(WorkspaceError, match="bulletproof init"):
        Workspace.open(tmp_path)


def test_proposals_never_arrive_confirmed_or_twice(ws):
    fact = Fact(id="a", text="Built it.", status="confirmed", confirmed_on="2026-01-01")
    [added] = ws.add_proposals([fact])
    assert (added.status, added.confirmed_on) == ("proposed", None)
    assert ws.add_proposals([fact]) == []
    [other] = ws.add_proposals([Fact(id="a", text="Something else.")])
    assert other.id == "a-2"


def test_editing_a_confirmed_fact_needs_a_new_confirmation(ws):
    ws.add_proposals([Fact(id="a", text="Built it.")])
    assert ws.set_status("a", "confirmed").confirmed_on is not None
    edited = ws.edit_fact("a", text="Built it alone.")
    assert (edited.status, edited.confirmed_on) == ("proposed", None)
    with pytest.raises(WorkspaceError, match="No fact"):
        ws.set_status("ghost", "confirmed")


@pytest.mark.parametrize("name", ["../../evil.md", "..\\..\\evil.md", "/etc/evil.md"])
def test_uploads_cannot_leave_the_context_folder(ws, name):
    assert ws.add_context(name, b"x") == ws.root / "context" / "evil.md"


@pytest.mark.parametrize("name", ["../x", "", "A B", "x/y"])
def test_names_are_validated(ws, name):
    with pytest.raises(WorkspaceError, match="valid name"):
        ws.application(name)


def test_broken_yaml_is_reported_with_its_file(ws):
    (ws.root / "profile.yaml").write_text("name: [")
    with pytest.raises(WorkspaceError, match="profile.yaml"):
        ws.profile()
    (ws.root / "facts.yaml").write_text("- {id: a, text: x}\n- {id: a, text: y}\n")
    with pytest.raises(WorkspaceError, match="duplicate"):
        ws.facts()


def test_private_terms_skip_comments(ws):
    (ws.root / "private_terms.txt").write_text("# note\n\nProject X\n")
    assert ws.private_terms() == ["Project X"]


def test_reads_word_documents_and_rejects_the_rest(tmp_path):
    document = Document()
    document.add_paragraph("Hello")
    document.add_table(1, 1).cell(0, 0).text = "Cell"
    document.save(tmp_path / "a.docx")
    assert read_document(tmp_path / "a.docx") == "Hello\nCell"
    for name, message in [("a.exe", "unsupported"), ("b.pdf", "read"), ("c.md", "no text")]:
        (tmp_path / name).write_bytes(b" ")
        with pytest.raises(DocumentError, match=message):
            read_document(tmp_path / name)


def test_chunks_cover_the_whole_text():
    text = "\n\n".join(f"paragraph {i}" for i in range(500))
    parts = chunks(text, size=1000, overlap=100)
    assert len(parts) > 1
    assert all(f"paragraph {i}" in "".join(parts) for i in range(500))
    assert max(map(len, parts)) <= 1000
