from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from bulletproof.api import create_app
from bulletproof.demo import JOB_AD

URL = "http://127.0.0.1"


@pytest.fixture
def client(ws, tmp_path) -> TestClient:
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<h1>app</h1>")
    (tmp_path / "secret.txt").write_text("secret")
    return TestClient(create_app(ws, static=static), base_url=URL)


def test_the_whole_journey(client):
    files = {"file": ("more.md", b"- Built a small tool in Rust.\n", "text/markdown")}
    assert client.post("/api/context", files=files).status_code == 201
    assert len(client.get("/api/context").json()) == 2

    report = client.post("/api/extract").json()
    assert "Increased revenue by 300%." in report["dropped"]
    for fact in client.get("/api/facts").json():
        url = f"/api/facts/{fact['id']}/status"
        assert client.post(url, json={"status": "confirmed"}).json()["confirmed_on"]

    assert client.post("/api/variants?name=general").status_code == 201
    base = client.get("/api/variants").json()[0]
    base["summary"] = "Backend engineer working in Python."
    assert client.put("/api/variants/general", json=base).status_code == 200
    assert client.get("/api/variants/general/pdf").content.startswith(b"%PDF")

    [page] = client.get("/api/variants/general/preview").json()
    assert page.startswith("data:image/png;base64,")

    created = client.post("/api/applications", json={"name": "acme", "job_ad": JOB_AD})
    assert created.status_code == 201
    assert created.json()["report"]["final"] is False
    assert client.post("/api/applications/acme/approve").json()["report"]["final"] is True
    assert len(client.get("/api/applications/acme/preview").json()) == 1
    assert client.get("/api/applications/acme/pdf").headers["content-type"] == "application/pdf"
    assert [a["status"] for a in client.get("/api/applications").json()] == ["approved"]

    application = client.get("/api/applications/acme").json()["application"]
    saved = client.put("/api/applications/acme", json=application).json()
    assert saved["application"]["status"] == "draft"
    assert client.get("/api/status").json()["facts"]["confirmed"] == 7


def test_editing_a_fact_resets_its_status(client):
    client.post("/api/extract")
    fact = client.get("/api/facts").json()[0]
    client.post(f"/api/facts/{fact['id']}/status", json={"status": "confirmed"})
    edited = client.patch(f"/api/facts/{fact['id']}", json={"text": "Changed."}).json()
    assert (edited["text"], edited["status"]) == ("Changed.", "proposed")


def test_errors_are_explained(client):
    assert client.post("/api/variants?name=general").status_code == 400
    assert client.post("/api/variants?name=../x").status_code == 400
    assert client.get("/api/applications/none").status_code == 400
    assert client.get("/api/nothing").status_code == 404
    bad = {"file": ("a.exe", b"x", "application/octet-stream")}
    assert client.post("/api/context", files=bad).status_code == 415


def test_other_sites_cannot_use_the_api(client):
    evil = {"origin": "https://evil.example"}
    assert client.post("/api/extract", headers=evil).status_code == 403
    assert client.get("/api/facts", headers={"host": "evil.example"}).status_code == 400
    assert client.get("/api/facts", headers={"origin": "http://localhost:5173"}).status_code == 200


def test_settings_do_not_accept_commands_or_key_names(client, ws):
    body = {"provider": "demo", "command": ["rm"], "api_key_env": "HOME"}
    assert client.put("/api/settings", json=body).status_code == 200
    assert ws.config().llm.command == []
    assert ws.config().llm.api_key_env == "BULLETPROOF_API_KEY"
    incomplete = client.put("/api/settings", json={"provider": "api"})
    assert incomplete.status_code == 502
    assert ws.config().llm.provider == "demo"


def test_a_key_can_be_saved_and_removed_but_never_read(client, ws, tmp_path):
    body = {"provider": "api", "model": "mistral/some-model", "api_key": "sk-secret"}
    saved = client.put("/api/settings", json=body)
    assert saved.json()["saved_keys"] == ["mistral"]
    assert "sk-secret" not in saved.text + client.get("/api/settings").text
    assert not [p for p in ws.root.rglob("*") if p.is_file() and b"sk-secret" in p.read_bytes()]
    kept = client.put("/api/settings", json=body | {"api_key": None})
    assert kept.json()["saved_keys"] == ["mistral"]
    removed = client.put("/api/settings", json=body | {"api_key": ""})
    assert removed.json()["saved_keys"] == []


def test_translations_and_templates(client):
    client.post("/api/extract")
    fact = client.get("/api/facts").json()[0]
    client.post(f"/api/facts/{fact['id']}/status", json={"status": "confirmed"})
    assert len(client.post("/api/translate/it").json()) == 1
    url = f"/api/facts/{fact['id']}/translations/it"
    edited = client.put(url, json={"text": "Tradotto."}).json()
    assert edited["translations"]["it"]["status"] == "proposed"
    assert client.post(f"{url}/confirm").json()["translations"]["it"]["status"] == "confirmed"
    base = client.post("/api/variants?name=italiano&language=it").json()
    assert base["language"] == "it"

    names = [t["name"] for t in client.get("/api/templates").json()]
    assert "classic" in names
    [page] = client.get("/api/templates/classic/preview?language=it").json()
    assert page.startswith("data:image/png")
    assert client.put("/api/variants/italiano", json=base | {"template": "x"}).status_code == 400
    bad = {"file": ("mine.typ", b"#let x = ", "text/plain")}
    assert "does not work" in client.post("/api/templates", files=bad).json()["detail"]
    wrong = {"file": ("mine.tex", b"x", "text/plain")}
    assert client.post("/api/templates", files=wrong).status_code == 415


def test_the_model_can_be_tested(client):
    assert client.post("/api/settings/test").json() == {"answer": "ready"}
    assert "openai" in client.get("/api/models").json()


def test_profile_round_trip(client):
    profile = client.get("/api/profile").json()
    profile["name"] = "Sam"
    client.put("/api/profile", json=profile)
    assert client.get("/api/profile").json()["name"] == "Sam"


def test_frontend_routes_and_path_traversal(client):
    assert "app" in client.get("/facts").text
    assert "secret" not in client.get("/%2e%2e/secret.txt").text
