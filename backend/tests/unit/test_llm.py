from __future__ import annotations

import json
import sys

import httpx
import pytest
from pydantic import BaseModel

from bulletproof.llm import (
    ApiProvider,
    CommandProvider,
    LLMError,
    Task,
    ask,
    build_provider,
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


def api(handler, **kwargs) -> ApiProvider:
    config = {"provider": "api", "base_url": "https://llm.example/v1/", "model": "m"} | kwargs
    return ApiProvider(LLMConfig(**config), transport=httpx.MockTransport(handler))


def test_api_provider_sends_the_key_and_reads_the_answer(monkeypatch):
    monkeypatch.setenv("BULLETPROOF_API_KEY", "secret")

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://llm.example/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer secret"
        assert json.loads(request.content)["model"] == "m"
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    assert api(handler).run(TASK) == "hi"


def test_api_errors_are_readable(monkeypatch):
    monkeypatch.setenv("BULLETPROOF_API_KEY", "secret")
    with pytest.raises(LLMError, match="429"):
        api(lambda r: httpx.Response(429, text="slow down")).run(TASK)
    with pytest.raises(LLMError, match="unexpected"):
        api(lambda r: httpx.Response(200, json={})).run(TASK)


def test_api_configuration_is_checked(monkeypatch):
    monkeypatch.delenv("BULLETPROOF_API_KEY", raising=False)
    with pytest.raises(LLMError, match="environment variable"):
        api(None)
    with pytest.raises(LLMError, match="https"):
        api(None, base_url="http://llm.example/v1")
    with pytest.raises(LLMError, match="base_url"):
        api(None, base_url="")
    assert api(None, base_url="http://localhost:11434/v1").key == ""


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
