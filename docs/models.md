# Connect a model

There are three ways to use Bulletproof CV with a model. The rules are the same in all of them.

## 1. The assistant in your terminal

Best if you already pay for a subscription to a coding assistant. Open it inside your workspace:

```bash
bulletproof init my-cv && cd my-cv
claude      # or codex, gemini, or any assistant that reads AGENTS.md
```

Then ask: *"Read the documents in context/ and propose facts for my CV."* The assistant follows the
workspace's `AGENTS.md` and uses the `bulletproof` command. You sign in to the assistant as usual;
Bulletproof CV never sees your account. The provider setting can stay on `none`.

## 2. An API key or a local model

Any endpoint with the OpenAI chat completions format works. Set the key, then choose the provider
in Settings or in `config.yaml`:

```bash
export BULLETPROOF_API_KEY=...
bulletproof serve
```

```yaml
llm:
  provider: api
  base_url: http://localhost:11434/v1   # Ollama; local models need no key
  model: your-model-name
```

| Provider | Base URL |
|---|---|
| OpenAI | `https://api.openai.com/v1` |
| Gemini | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Anthropic | `https://api.anthropic.com/v1` |
| Ollama | `http://localhost:11434/v1` |

Anthropic describes its compatible endpoint as meant for testing rather than production use.

## 3. Any command

A program that reads a prompt on standard input and prints the answer can be a provider:

```yaml
llm:
  provider: command
  command: [codex, exec, --sandbox, read-only, --skip-git-repo-check, "-"]
```

It runs in an empty temporary folder. Check that your provider's terms allow this use: some do not
let other tools send requests through a personal subscription. In that case use option 1 or 2.

## What leaves your machine

With a remote model, the text of your documents, your confirmed facts and the job ad are sent to
that provider. With a local model, nothing leaves your machine.
