from __future__ import annotations

import json

import pytest
import yaml
from PIL import Image
from typer.testing import CliRunner

from bulletproof import cli
from bulletproof.demo import JOB_AD
from bulletproof.workspace import Workspace

runner = CliRunner()


def run(*args: object, code: int = 0, **kwargs) -> str:
    result = runner.invoke(cli.app, [str(a) for a in args], **kwargs)
    assert result.exit_code == code, result.output
    return result.output


@pytest.fixture
def person(monkeypatch):
    """Pretend a person is at the terminal."""
    monkeypatch.setattr(cli, "require_person", lambda action: None)


def test_the_whole_journey(ws, tmp_path, person):
    w = ("-w", ws.root)
    assert "dropped   Increased revenue" in run("extract", *w)
    run("review", *w, input="y\n" * 5 + "n\n")
    assert len(json.loads(run("facts", "--status", "confirmed", "--json", *w))) == 5
    run("base", *w)
    (tmp_path / "ad.md").write_text(JOB_AD)
    assert "Kafka" in run("tailor", "acme", tmp_path / "ad.md", *w)
    assert "Draft PDF, 1 page" in run("build", "acme", *w)
    run("approve", "acme", *w, input="y\n")
    assert "Final PDF" in run("build", "acme", *w)
    assert "Draft PDF" in run("build", "general", *w)


def test_scripts_and_assistants_cannot_confirm_or_approve(ready):
    for command in (["review"], ["approve", "acme"]):
        assert "needs a person" in run(*command, "-w", ready.root, code=2)


def test_init_and_add(tmp_path):
    run("init", tmp_path / "new")
    (tmp_path / "cv.md").write_text("Built things.")
    run("add", tmp_path / "cv.md", "-w", tmp_path / "new")
    assert [p.name for p in Workspace.open(tmp_path / "new").context_files()] == ["cv.md"]
    assert "not a file" in run("add", tmp_path / "ghost.md", "-w", tmp_path / "new", code=1)
    assert "not a workspace" in run("facts", "-w", tmp_path, code=1)


def test_propose_checks_the_evidence(ws, tmp_path):
    good = {
        "id": "api",
        "position": "northwind",
        "text": "Led the API redesign.",
        "source": "northwind-notes.md",
        "evidence": "Led the redesign of the shipment tracking API",
        "status": "confirmed",
    }
    items = [good, {**good, "id": "fake", "evidence": "Won the Nobel prize"}]
    (tmp_path / "facts.yaml").write_text(yaml.safe_dump(items))
    output = run("propose", tmp_path / "facts.yaml", "-w", ws.root)
    assert "dropped   fake" in output
    assert [(f.id, f.status) for f in ws.facts()] == [("api", "proposed")]
    (tmp_path / "bad.yaml").write_text("just text")
    assert "not a valid list" in run("propose", tmp_path / "bad.yaml", "-w", ws.root, code=1)


def test_build_fails_when_a_rule_is_broken(ready):
    (ready.root / "private_terms.txt").write_text("Northwind\n")
    assert "private term" in run("build", "general", "-w", ready.root, code=1)


def test_choosing_a_model(ws):
    run("model", "ollama_chat/llama", "--base-url", "http://localhost:11434", "-w", ws.root)
    assert ws.config().llm.model == "ollama_chat/llama"
    assert "Unknown provider" in run("model", "nonsense/x", "-w", ws.root, code=1)
    assert ws.config().llm.model == "ollama_chat/llama"


def test_italian_and_templates(ready, tmp_path, person):
    w = ("-w", ready.root)
    facts = [f.id for f in ready.facts()]
    (tmp_path / "it.yaml").write_text(yaml.safe_dump({facts[0]: "Tradotto."}))
    assert "Tradotto." in run("translate", "--file", tmp_path / "it.yaml", *w)
    run("translate", *w)
    assert "Skills differ" in run("review", *w, input="y\n" * len(facts))
    run("base", "--name", "italiano", "--language", "it", *w)
    assert ready.variant("italiano").language == "it"

    assert "basic-resume" in run("template", "list", *w)
    (tmp_path / "mine.typ").write_text("#let x = ")
    assert "does not work" in run("template", "add", tmp_path / "mine.typ", *w, code=1)


def test_setting_pictures(ws, tmp_path):
    Image.new("RGB", (50, 50)).save(tmp_path / "me.png")
    run("picture", tmp_path / "me.png", "-w", ws.root)
    run("picture", tmp_path / "me.png", "--badge", "Cloud Engineer", "-w", ws.root)
    profile = ws.profile()
    assert (profile.photo, profile.certifications[0].badge) == ("me.jpg", "me-2.jpg")
    assert "no certification" in run("picture", "x", "--badge", "Ghost", "-w", ws.root, code=1)
