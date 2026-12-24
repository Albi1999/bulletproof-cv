"""Language model access. The rest of the app only sees ``Provider.run``."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass, field
from typing import Any, Protocol, TypeVar
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel, ValidationError

from bulletproof.models import LLMConfig

T = TypeVar("T", bound=BaseModel)
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class LLMError(Exception):
    """The model could not be reached or did not return something usable."""


@dataclass
class Task:
    kind: str  # "extract" or "tailor"
    system: str
    prompt: str
    payload: dict[str, Any] = field(default_factory=dict)  # structured input, for the demo model


class Provider(Protocol):
    def run(self, task: Task) -> str: ...


class ApiProvider:
    """Any endpoint that speaks the OpenAI chat completions format."""

    def __init__(self, config: LLMConfig, transport: httpx.BaseTransport | None = None) -> None:
        url = urlparse(config.base_url)
        if not config.model or not url.hostname:
            raise LLMError("Set llm.base_url and llm.model in config.yaml or in Settings")
        self.local = url.hostname in LOCAL_HOSTS
        if url.scheme != "https" and not self.local:
            raise LLMError("llm.base_url must use https unless it points to this machine")
        self.key = os.environ.get(config.api_key_env, "")
        if not self.key and not self.local:
            raise LLMError(f"Set the environment variable {config.api_key_env} to your API key")
        self.config, self.transport = config, transport

    def run(self, task: Task) -> str:
        messages = [
            {"role": "system", "content": task.system},
            {"role": "user", "content": task.prompt},
        ]
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        try:
            with httpx.Client(
                timeout=self.config.timeout_seconds, transport=self.transport
            ) as client:
                response = client.post(
                    self.config.base_url.rstrip("/") + "/chat/completions",
                    json={"model": self.config.model, "messages": messages},
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"Could not reach the model: {type(exc).__name__}") from exc
        if response.is_error:
            raise LLMError(f"The model API answered {response.status_code}: {response.text[:300]}")
        try:
            return response.json()["choices"][0]["message"]["content"] or ""
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise LLMError("The model API sent an unexpected response") from exc


class CommandProvider:
    """Any program that reads a prompt on stdin and prints the answer on stdout."""

    def __init__(self, config: LLMConfig) -> None:
        if not config.command:
            raise LLMError("Set llm.command in config.yaml")
        self.config = config

    def run(self, task: Task) -> str:
        # An empty working directory: the program gets the prompt, not the workspace.
        with tempfile.TemporaryDirectory(prefix="bulletproof-") as cwd:
            try:
                result = subprocess.run(
                    self.config.command,
                    input=f"{task.system}\n\n{task.prompt}",
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    cwd=cwd,
                    timeout=self.config.timeout_seconds,
                )
            except FileNotFoundError:
                raise LLMError(f"Command not found: {self.config.command[0]}") from None
            except subprocess.TimeoutExpired:
                raise LLMError("The command took too long to answer") from None
        if result.returncode:
            detail = (result.stderr or result.stdout).strip()[-300:]
            raise LLMError(f"The command failed with code {result.returncode}: {detail}")
        return result.stdout


def build_provider(config: LLMConfig) -> Provider:
    match config.provider:
        case "api":
            return ApiProvider(config)
        case "command":
            return CommandProvider(config)
        case "demo":
            from bulletproof.demo import DemoProvider

            return DemoProvider()
    raise LLMError(
        "No model is configured. Choose one in Settings, or let your terminal assistant do the "
        "work: see AGENTS.md in the workspace."
    )


def parse_json(text: str) -> Any:
    """Read the JSON object in an answer, with or without a code fence or prose around it."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    body = fenced[1] if fenced else text
    start = body.find("{")
    if start < 0:
        raise ValueError("no JSON object in the answer")
    return json.JSONDecoder().raw_decode(body[start:])[0]


def ask(provider: Provider, task: Task, model: type[T]) -> T:
    """Run a task and validate the answer, giving the model one chance to fix its format."""
    problem = ""
    for _ in range(2):
        retry = f"\n\nYour previous answer was not valid ({problem}). Return only the JSON."
        prompt = task.prompt + (retry if problem else "")
        answer = provider.run(Task(task.kind, task.system, prompt, task.payload))
        try:
            return model.model_validate(parse_json(answer))
        except (ValueError, ValidationError) as exc:
            problem = str(exc)[:500]
    raise LLMError(f"The model did not return a valid answer: {problem}")
