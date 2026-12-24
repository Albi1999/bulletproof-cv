"""Language model access. The rest of the app only sees ``Provider.run``."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import warnings
from dataclasses import dataclass, field
from types import ModuleType
from typing import Any, Protocol, TypeVar
from urllib.parse import urlparse

from pydantic import BaseModel, ValidationError

from bulletproof import keys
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


def _litellm() -> ModuleType:
    """Load LiteLLM on first use: it takes seconds, and most commands do not need it."""
    # Use the model list in the package instead of downloading one, and ignore stray .env files.
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    os.environ.setdefault("LITELLM_MODE", "PRODUCTION")
    # Harmless notes about LiteLLM's own types, printed on the first call.
    warnings.filterwarnings("ignore", message=".*ReadOnly.*", category=UserWarning)
    import litellm

    litellm.suppress_debug_info = True
    return litellm


def _providers() -> set[str]:
    return {str(getattr(p, "value", p)) for p in _litellm().provider_list}


def model_id(config: LLMConfig) -> str:
    """The LiteLLM id, "provider/model". A bare name behind a base URL is OpenAI-compatible."""
    if "/" not in config.model and config.model and config.base_url:
        return f"openai/{config.model}"
    return config.model


def key_owner(config: LLMConfig) -> str:
    """Who a saved key belongs to. A key for one host is never sent to another."""
    vendor = model_id(config).split("/")[0]
    host = urlparse(config.base_url).hostname
    return f"{vendor}@{host}" if host else vendor


class ApiProvider:
    """Any model LiteLLM can reach, with the user's own key."""

    def __init__(self, config: LLMConfig) -> None:
        self.model = model_id(config)
        vendor, _, name = self.model.partition("/")
        if not vendor or not name:
            raise LLMError("Choose a provider and a model")
        self.local = False
        if config.base_url:
            url = urlparse(config.base_url)
            self.local = url.hostname in LOCAL_HOSTS
            if not url.hostname or url.scheme not in ("http", "https"):
                raise LLMError("The base URL is not valid")
            if url.scheme != "https" and not self.local:
                raise LLMError("The base URL must use https unless it points to this machine")
        if vendor not in _providers():
            raise LLMError(f"Unknown provider: {vendor}")
        self.config = config
        self.key = os.environ.get(config.api_key_env, "") or keys.get(key_owner(config))
        if not self.key and config.base_url and vendor == "openai":
            # Without this LiteLLM would send OPENAI_API_KEY to a server that is not OpenAI.
            self.key = "none"

    def run(self, task: Task) -> str:
        litellm = _litellm()
        try:
            response = litellm.completion(
                model=self.model,
                messages=[
                    {"role": "system", "content": task.system},
                    {"role": "user", "content": task.prompt},
                ],
                api_key=self.key or None,  # None: LiteLLM reads the provider's own variable
                base_url=self.config.base_url or None,
                timeout=self.config.timeout_seconds,
                drop_params=True,
            )
            return response.choices[0].message.content or ""
        except Exception as exc:  # LiteLLM raises many types, some of them the provider's own
            raise LLMError(self._explain(exc)) from exc

    def _explain(self, exc: Exception) -> str:
        detail = str(exc)
        if self.key:
            detail = detail.replace(self.key, "***")
        if type(exc).__name__ == "AuthenticationError" or re.search(
            r"missing.{0,30}(api.key|credentials)", detail, re.IGNORECASE
        ):
            return f"The API key for {self.model.split('/')[0]} is missing or was refused"
        return f"The model did not answer ({type(exc).__name__}): {detail[:300]}"


# Providers that serve chat models but have none in LiteLLM's own list.
UNLISTED = ("github", "hosted_vllm", "huggingface", "lm_studio", "llamafile", "ollama_chat", "poe")
# These sign in with a personal subscription, which their terms may not allow here.
SUBSCRIPTION = {"chatgpt", "github_copilot", "microsoft_365_copilot"}
ALIASES = {"bedrock_converse": "bedrock"}


def catalog() -> dict[str, list[str]]:
    """Known chat models by provider, as suggestions. Any other LiteLLM id works too."""
    known = _providers() - SUBSCRIPTION
    found: dict[str, set[str]] = {name: set() for name in UNLISTED if name in known}
    for name, info in _litellm().model_cost.items():
        listed = str(info.get("litellm_provider", ""))
        vendor = ALIASES.get(listed, listed.split("-")[0] if "vertex_ai-" in listed else listed)
        if "commitment" in name:  # Bedrock billing variants, not models
            continue
        if info.get("mode") in ("chat", "responses") and vendor in known:
            found.setdefault(vendor, set()).add(name.removeprefix(f"{vendor}/"))
    return {vendor: sorted(found[vendor]) for vendor in sorted(found)}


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
                result = subprocess.run(  # noqa: S603 - the command is the user's own setting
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
