# Contributing

Thank you for helping. Small contributions are welcome too.

## Where to start

- **Technical terms:** add missing ones to [`terms.txt`](backend/src/bulletproof/data/terms.txt), so
  that job ads are compared with CVs more accurately. No code needed.
- **PDF templates:** see [docs/templates.md](docs/templates.md).
- **Document formats** the app cannot read yet.
- **Bugs and ideas:** open an issue. For anything large, do it before you write code, so we can agree on
  the approach. Report security problems as described in [SECURITY.md](SECURITY.md).

Never include a real CV or other personal data, not even in an issue, a screenshot or a test.

## Set up

You need Python 3.11 or later and Node.js 24. [uv](https://docs.astral.sh/uv/) is recommended, because it
installs the exact versions we test.

```bash
git clone https://github.com/<your-user>/bulletproof-cv   # your fork
cd bulletproof-cv
make install
make demo                                                 # the app with a fictional person
(cd frontend && npx playwright install chromium)          # once, for the browser tests
make lint test                                            # everything the pipeline runs, except the scans
```

[AGENTS.md](AGENTS.md) has the rules of the code, for people and for coding assistants.
[docs/architecture.md](docs/architecture.md) explains how the parts fit together.

## Open a pull request

1. Work on a branch of your fork, and keep each pull request to one topic.
2. Add a test for what you change.
3. Write commits and the pull request title as
   [Conventional Commits](https://www.conventionalcommits.org), such as `feat: read ODT documents`.
4. Every check must pass, and the maintainer, [Alberto](https://github.com/Albi1999), must approve.
   A new push needs a new approval. Nobody can push to `main` directly.

You keep the copyright of your contribution, and it is published under the
[license of the project](LICENSE), AGPL-3.0. Templates in `data/templates` are MIT instead.

## Releases

Every push to `main` that passes the tests is released if it contains something for users. The commit
messages ([Conventional Commits](https://www.conventionalcommits.org)) decide the version:

| Commit | Release |
| --- | --- |
| `fix:` or `perf:` | patch, such as 0.1.0 to 0.1.1 |
| `feat:` | minor, such as 0.1.1 to 0.2.0 |
| `feat!:` or a `BREAKING CHANGE:` footer | minor until 1.0, then major |
| `docs:`, `ci:`, `build:`, `test:`, `refactor:`, `chore:` | none |
