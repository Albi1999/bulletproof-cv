from __future__ import annotations

import sys

import pytest
from pydantic import BaseModel

from bulletproof import keys
from bulletproof.llm import (
    ApiProvider,
    CommandProvider,
    LLMError,
    Task,
    ask,
    build_provider,
    catalog,
    parse_json,
)
from bulletproof.models import LLMConfig

TASK = Task("extract", "system", "prompt")


class Answer(BaseModel):
    value: int


class Scripted:
    def __init__(self, *answers: str) -> None:
        self.answers, self.prompts = list(answers), []

    def run(self, task: Task) -> str:
        self.prompts.append(task.prompt)
        return self.answers.pop(0)


@pytest.mark.parametrize(
    "text", ['{"value": 1}', 'Sure!\n```json\n{"value": 1}\n```', 'Here: {"value": 1} done.']
)
def test_parse_json_tolerates_wrapping(text):
    assert parse_json(text) == {"value": 1}


def test_ask_retries_once_with_the_problem():
    provider = Scripted("no json here", '{"value": 2}')
    assert ask(provider, TASK, Answer).value == 2
    assert "not valid" in provider.prompts[1]


def test_ask_gives_up_after_two_answers():
    with pytest.raises(LLMError, match="valid answer"):
        ask(Scripted("nope", '{"value": "x"}'), TASK, Answer)


def api(**kwargs) -> ApiProvider:
    return ApiProvider(LLMConfig(**{"provider": "api"} | kwargs))


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ({}, "Choose a provider"),
        ({"model": "gpt"}, "Choose a provider"),
        ({"model": "nonsense/x"}, "Unknown provider: nonsense"),
        ({"model": "openai/x", "base_url": "http://llm.example/v1"}, "https"),
        ({"model": "openai/x", "base_url": "file:///etc/passwd"}, "not valid"),
    ],
)
def test_api_configuration_is_checked(config, message):
    with pytest.raises(LLMError, match=message):
        api(**config)


def test_a_key_is_only_used_for_the_host_it_was_saved_for(monkeypatch):
    keys.put("openai", "sk-openai")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-environment")
    assert api(model="openai/m").key == "sk-openai"
    assert api(model="m", base_url="https://other.example/v1").key == "none"
    assert api(model="mistral/m").key == ""
    monkeypatch.setenv("BULLETPROOF_API_KEY", "explicit")
    assert api(model="openai/m").key == "explicit"


def test_keys_are_private_and_can_be_removed(tmp_path):
    keys.put("openai", " secret ")
    keys.put("mistral", "other")
    file = tmp_path / "config/bulletproof-cv/keys.json"
    assert file.stat().st_mode & 0o077 == 0
    assert (keys.get("openai"), keys.saved()) == ("secret", ["mistral", "openai"])
    keys.put("openai", "")
    assert keys.saved() == ["mistral"]
    file.write_text("broken")
    assert keys.saved() == []


def test_the_catalog_suggests_chat_models_by_provider():
    models = catalog()
    assert {"openai", "anthropic", "gemini", "mistral", "ollama_chat"} <= models.keys()
    assert models["anthropic"] and not any("embedding" in m for m in models["openai"])
    assert "chatgpt" not in models


def command(code: str, **kwargs) -> CommandProvider:
    config = LLMConfig(provider="command", command=[sys.executable, "-c", code], **kwargs)
    return CommandProvider(config)


def test_command_provider_uses_stdin_and_an_empty_folder():
    code = "import os,sys; print(sys.stdin.read().upper(), os.listdir('.'))"
    assert command(code).run(TASK).split() == ["SYSTEM", "PROMPT", "[]"]


def test_command_failures_are_readable():
    with pytest.raises(LLMError, match="code 3: boom"):
        command("import sys; print('boom', file=sys.stderr); sys.exit(3)").run(TASK)
    with pytest.raises(LLMError, match="too long"):
        command("import time; time.sleep(5)", timeout_seconds=1).run(TASK)
    with pytest.raises(LLMError, match="not found"):
        CommandProvider(LLMConfig(command=["no-such-program-here"])).run(TASK)


def test_no_provider_explains_the_options():
    with pytest.raises(LLMError, match="AGENTS.md"):
        build_provider(LLMConfig())
