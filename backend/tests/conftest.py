from __future__ import annotations

from pathlib import Path

import pytest

from bulletproof import engine
from bulletproof.demo import DemoProvider, create_demo
from bulletproof.workspace import Workspace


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
