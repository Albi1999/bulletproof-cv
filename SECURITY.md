# Security

Please report a vulnerability [in private](https://github.com/Albi1999/bulletproof-cv/security/advisories/new),
not in a public issue. Only the latest version on `main` gets fixes.

## What runs on every change

| Check | Tool |
|---|---|
| Known vulnerabilities and malicious packages, Python and npm | OSV-Scanner on both lockfiles |
| Registry signatures of npm packages | `npm audit signatures` |
| New dependencies in a pull request | GitHub dependency review |
| Code: Python, TypeScript and the workflows | CodeQL, plus Ruff's security rules |
| Secrets, in the whole history | Gitleaks |
| Workflow mistakes | zizmor |

An advisory that does not affect the app can be excepted in `backend/osv-scanner.toml`, with a reason
and an end date.

The scans also run every week, because new advisories appear for code that did not change. Actions
are pinned to a commit, dependencies to a lockfile. Dependabot waits a week before it proposes an
ordinary update, and does not wait for security updates.

The design choices that protect your data are in [docs/architecture.md](docs/architecture.md#security).
