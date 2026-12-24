# Bulletproof CV

[![CI](https://github.com/Albi1999/bulletproof-cv/actions/workflows/ci.yml/badge.svg)](https://github.com/Albi1999/bulletproof-cv/actions/workflows/ci.yml)
[![Security](https://github.com/Albi1999/bulletproof-cv/actions/workflows/security.yml/badge.svg)](https://github.com/Albi1999/bulletproof-cv/actions/workflows/security.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-14532d.svg)](LICENSE)

**AI-tailored CVs where every bullet has a proof.** AI proposes, you confirm, code enforces.

Most AI CV tools rewrite you to match the job ad. This one does the opposite. It builds an archive
of true facts about your work, and tailors each CV by *choosing* among them. The model cannot add a
skill, a number or a result you did not confirm, because it only returns ids and plain code checks
the rest. It also tells you what the ad asks for and you do not have.

![A tailored application with its checks and gaps](docs/images/application.png)

## Try it in two minutes

You need Python 3.11+ and Node 22+. The demo uses a fictional person and works offline, with no key.
`make install` uses [uv](https://docs.astral.sh/uv/) when you have it; otherwise Debian and Ubuntu also
need the `python3-venv` package.

```bash
git clone https://github.com/Albi1999/bulletproof-cv.git && cd bulletproof-cv
make install
make demo          # http://127.0.0.1:8770
```

## Use it for real

```bash
source backend/.venv/bin/activate && make build
bulletproof init ~/my-cv && cd ~/my-cv
bulletproof serve
```

1. **Profile.** Enter your jobs, degrees and certifications.
2. **Documents.** Upload old CVs, notes and READMEs, then choose *Find facts*.
3. **Facts.** Confirm, edit or reject each proposal, next to the quote it comes from.
4. **Base CVs.** Make one honest CV for each angle you apply with.
5. **Applications.** Paste a job ad, read the gaps, approve, download the PDF.

![Reviewing proposed facts](docs/images/facts.png)

## Pick your model

| You have | Do this |
|---|---|
| A subscription to a coding assistant | Open it inside your workspace. It follows `AGENTS.md` and uses the command line |
| An API key | Choose any of 100+ providers in Settings, through [LiteLLM](https://docs.litellm.ai/docs/providers) |
| A local model, for example with Ollama | Choose it in Settings. Nothing leaves your machine |

Details are in [docs/models.md](docs/models.md).

The interface is in English and Italian, with a light and a dark theme.

![The same application in Italian with the dark theme](docs/images/dark-italian.png)

## Command line

```bash
bulletproof model mistral/mistral-large-latest   # choose a model, save its key
bulletproof add old-cv.pdf notes.md     # copy documents into the workspace
bulletproof extract                     # the model proposes facts
bulletproof review                      # you confirm or reject them
bulletproof base general                # base CV from confirmed facts
bulletproof tailor acme-backend ad.md   # select facts for a job ad
bulletproof build acme-backend          # PDF and checks; exits with 1 if a rule is broken
bulletproof approve acme-backend        # you sign off; the draft mark goes away
```

`review` and `approve` need a person at the keyboard. Scripts and assistants cannot run them.

## Your data

Your workspace is a folder of plain files that you own. `bulletproof init` adds a `.gitignore` that
keeps raw documents and private terms out of version control. With a remote model, the text you
process is sent to that provider. There is no telemetry.

## How it works

[docs/architecture.md](docs/architecture.md) covers the design, every rule and the known limits.

| Part | Built with |
|---|---|
| Backend and command line | Python, FastAPI, Pydantic, Typer |
| PDF | Typst, with text that parsers can read |
| Models | LiteLLM |
| Web interface | React, TypeScript, Tailwind CSS |
| Tests | Unit, integration and end-to-end with Playwright, all offline |
| Security | Dependency, code, secret and workflow scans on every change: see [SECURITY.md](SECURITY.md) |

```bash
make test      # every suite
make help      # every command
```

## Contributing

Issues and pull requests are welcome, especially new entries for
[`terms.txt`](backend/src/bulletproof/data/terms.txt), PDF templates and document formats. Read
[AGENTS.md](AGENTS.md) first.

## License

[MIT](LICENSE)
