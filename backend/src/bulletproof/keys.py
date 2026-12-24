"""API keys, one per provider, in a file only the user can read.

The file is outside the workspace on purpose: people put workspaces in git.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def _path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "bulletproof-cv" / "keys.json"


def _load() -> dict[str, str]:
    try:
        data = json.loads(_path().read_text("utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def saved() -> list[str]:
    """The owners of the saved keys, never the keys."""
    return sorted(_load())


def get(owner: str) -> str:
    return _load().get(owner, "")


def put(owner: str, key: str) -> None:
    """Save a key. An empty key removes the saved one."""
    data = _load()
    data.pop(owner, None)
    if key.strip():
        data[owner] = key.strip()
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # mkstemp creates the file readable by its owner only.
    handle, temporary = tempfile.mkstemp(dir=path.parent)
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(data, file)
    os.replace(temporary, path)
