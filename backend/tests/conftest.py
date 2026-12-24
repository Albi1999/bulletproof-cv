from __future__ import annotations

import os
from pathlib import Path

import pytest

from bulletproof import engine
from bulletproof.demo import DemoProvider, create_demo
from bulletproof.workspace import Workspace


@pytest.fixture(autouse=True)
def no_real_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests must not see or change the keys of whoever runs them."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    for name in list(os.environ):
        if name.endswith(("_API_KEY", "_API_BASE", "_BASE_URL")):
            monkeypatch.delenv(name)


@pytest.fixture
def ws(tmp_path: Path) -> Workspace:
    """The demo workspace, before any fact is extracted."""
    return create_demo(tmp_path / "ws")


@pytest.fixture
def ready(ws: Workspace) -> Workspace:
    """Every proposal confirmed, plus a base CV."""
    engine.extract(ws, DemoProvider())
    for fact in ws.facts():
        ws.set_status(fact.id, "confirmed")
    engine.base_from_archive(ws)
    return ws
