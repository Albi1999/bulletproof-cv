"""LiteLLM against a local server that answers in each provider's own format."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from bulletproof import keys
from bulletproof.llm import ApiProvider, LLMError, Task
from bulletproof.models import LLMConfig

TASK = Task("extract", "system text", "prompt text")


class FakeProvider(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers["content-length"])).decode()
        self.server.seen.append((self.path, {k.lower(): v for k, v in self.headers.items()}, body))
        if "refuse" in body:
            status, answer = 401, {"error": {"message": "Bad key sk-secret"}}
        elif self.path.endswith("/chat/completions"):
            message = {"role": "assistant", "content": "hello"}
            choice = {"index": 0, "finish_reason": "stop", "message": message}
            status, answer = 200, {"id": "1", "object": "chat.completion", "choices": [choice]}
        else:
            content = [{"type": "text", "text": "hello"}]
            usage = {"input_tokens": 1, "output_tokens": 1}
            status = 200
            answer = {"id": "1", "type": "message", "role": "assistant", "model": "m"}
            answer |= {"content": content, "stop_reason": "end_turn", "usage": usage}
        data = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: object) -> None:
        pass


@pytest.fixture
def server():
    server = HTTPServer(("127.0.0.1", 0), FakeProvider)
    server.seen = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def ask(server: HTTPServer, model: str) -> str:
    vendor = model.split("/")[0]
    keys.put(f"{vendor}@127.0.0.1", "sk-secret")
    url = f"http://127.0.0.1:{server.server_port}"
    return ApiProvider(LLMConfig(provider="api", model=model, base_url=url)).run(TASK)


@pytest.mark.parametrize(
    ("model", "header", "value"),
    [
        ("openai/some-model", "authorization", "Bearer sk-secret"),
        ("mistral/some-model", "authorization", "Bearer sk-secret"),
        ("anthropic/some-model", "x-api-key", "sk-secret"),
    ],
)
def test_each_provider_gets_its_own_format(server, model, header, value):
    assert ask(server, model) == "hello"
    path, headers, body = server.seen[0]
    assert headers[header] == value
    assert path.endswith("/messages" if "anthropic" in model else "/chat/completions")
    assert "system text" in body and "prompt text" in body


def test_a_refused_key_is_explained_and_never_shown(server):
    with pytest.raises(LLMError, match="missing or was refused") as error:
        ask(server, "openai/refuse")
    assert "sk-secret" not in str(error.value)


def test_a_missing_key_is_explained():
    with pytest.raises(LLMError, match="The API key for gemini is missing"):
        ApiProvider(LLMConfig(provider="api", model="gemini/some-model")).run(TASK)
