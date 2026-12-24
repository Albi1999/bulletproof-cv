# Architecture

```mermaid
flowchart LR
    UI[Web interface] --> API[Local API]
    CLI[Command line] --> Engine
    Agent[Terminal assistant] --> CLI
    API --> Engine
    Engine --> Rules[Rules]
    Engine --> LLM[Model provider]
    Engine --> PDF[Typst PDF]
    Engine --> WS[(Workspace: YAML and Markdown)]
```

The web interface, the command line and terminal assistants all go through the same engine, so
they are all held to the same rules.

## Life of a claim

1. **Proposed.** A model or an assistant reads a document and suggests a claim with a quote.
   Code looks for the quote in the document. If it is not there, the claim is dropped. Numbers and
   technologies that appear in the claim but not in the quote become questions.
2. **Confirmed.** A person says it is true. Editing a confirmed claim sends it back to step 1.
3. **Used.** Base CVs and applications hold ids, not text, so tailoring cannot reword a claim.

## What the rules check

| Check | Why |
|---|---|
| Every id exists, is confirmed and belongs to that job | No invented or misplaced claims |
| Numbers and known skills in the summary appear in the archive | The summary is the only free text |
| At most `max_swaps` facts beyond the base CV | You stay the same person in every application |
| No word from `private_terms.txt` | Client and project names stay private |
| Every fact has a confirmed translation, when the CV is not in English | A translation is a claim too |
| The PDF has no word that is not in the CV | A template cannot add a claim |
| Page limit, and every line readable back from the PDF | Recruiters and parsers can read it |
| Warning above `coverage_warning` percent keyword overlap | The CV should not mirror the ad |

An application becomes final only after a person approves it. Any later edit, or a rule that starts
failing, removes the final PDF.

## Limits

- The rules check form and provenance, not truth. If you confirm something false, it goes in.
- The summary check knows numbers and the terms in `data/terms.txt`. It cannot judge claims such as
  "excellent communicator", so read the summary before you approve.
- A terminal assistant with write access to your workspace could edit `facts.yaml` directly. The
  commands refuse to confirm without a person, and the guide forbids it, but files are files: keep
  the workspace in git and look at the diff.

## Security

- The server listens on `127.0.0.1` and rejects requests from other sites and unknown host names.
- API keys come from the environment or from a file outside the workspace that only your user can
  read. They are tied to one provider and host, and never sent back to the browser.
- The browser cannot set the command to run; that needs an edit of `config.yaml`.
- Text reaches the PDF template as data, never as markup. Templates cannot read your files.

## Decisions

- **YAML files instead of a database.** You can read, edit, diff and back up your archive.
- **Typst instead of LaTeX.** It installs with pip and needs no system packages.
- **LiteLLM instead of our own client.** It speaks the format of every provider. It is a large
  dependency with a history of advisories, including malicious releases on PyPI, so there is a
  minimum version, a lockfile and a scan on every change. It loads only when a model is used, and
  works from its bundled model list instead of downloading one.
- **Translations keyed by the English text.** A missing Italian text does not compile. The backend
  speaks English only; the interface translates its messages, and a test finds the outdated ones.
