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

[LiteLLM](https://docs.litellm.ai/docs/providers) connects the app to more than a hundred
providers: OpenAI, Anthropic, Gemini, Mistral, Azure, Bedrock, OpenRouter, Ollama and so on.

In the web interface, open **Settings**, pick a provider and a model, paste the key and choose
**Save and test**. In the terminal:

```bash
bulletproof model mistral/mistral-large-latest     # asks for the key without showing it
bulletproof model ollama_chat/your-model --base-url http://localhost:11434
```

A model is always written `provider/name`, as in the LiteLLM documentation. The lists in Settings
are suggestions, so a model released yesterday works too. For a server that copies the OpenAI
format, such as vLLM or LM Studio, use the provider `openai` and set the base URL.

### Where the key comes from

The first one found is used:

1. The environment variable `BULLETPROOF_API_KEY`.
2. The key you saved in Settings or with `bulletproof model`. It is stored in
   `~/.config/bulletproof-cv/keys.json`, in plain text, readable only by your user. It belongs to
   one provider and one host, and is never sent to another.
3. The provider's own variables, such as `OPENAI_API_KEY`, `GEMINI_API_KEY` or `AWS_PROFILE`.
   Azure, Bedrock and Vertex AI need several values: the LiteLLM page of each one lists them.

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
