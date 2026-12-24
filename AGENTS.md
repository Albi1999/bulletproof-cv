# Working on this repository

This file is for contributors and coding assistants. The guide for assistants that help someone
with their own CV is [`backend/src/bulletproof/data/AGENTS.md`](backend/src/bulletproof/data/AGENTS.md);
`bulletproof init` copies it into every workspace.

- Everything is in English: code, comments, documentation and commits. The exceptions are
  the Italian texts in `frontend/src/lib/it.ts`, `languages.py`, the demo and the tests.
- The rules in `rules.py` are the product. A change that weakens one needs a reason and a test.
- Models propose. Only a person confirms a fact or approves a CV, in every interface.
- Model answers, documents and job ads are untrusted input.
- Tests run offline with the demo model. Never add real personal data, not even in a fixture.
- A new backend message needs its Italian text in `it.ts` too.
- Run `make lint test` before you open a pull request. Commits follow Conventional Commits.
