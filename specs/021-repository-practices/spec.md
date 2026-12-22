# 021: Repository practices (security policy, contributing, CI, credits)

Status: IN PROGRESS (2026-12-21). Documents, templates, `.gitignore` and a first CI are done; license, the security scans in CI and the public-only GitHub features wait.
Depends on: 013 (publish on GitHub: license and name), 016 (what CI builds)
Where to run: project root

## Context
- The repository has commits on `main` (2026-12-21) and the owner wants each next step as a pull request. The owner pushes; PRs are in English, with no AI co-author.
- Idea from [ebook2audiobook](https://github.com/DrewThomasson/ebook2audiobook): `SECURITY.md` (supported versions, how to report, what is in and out of scope, "security considerations for users"), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, issue templates (including a security report template) and GitHub Actions for tests and Docker builds.
- Owner request (2026-12-21): credit the projects that inspired this one in the documentation (done in `README.md`, section "Inspiration and related projects").
- License is still open (spec 013 D1, recommendation MIT). Third party engines are called as programs; PyMuPDF (AGPL) is not used.

## Goal
A repository that a stranger can trust and contribute to: a security policy that matches what the app really does, contribution rules, credits, and checks that run on every PR.

## Out of scope
Making the repository public (spec 013, owner's call). Releases and package publishing.

## Owner decisions
- [x] D1. Skipped for now (recommendation followed 2026-12-21). Code of conduct: adopt the Contributor Covenant, or skip it while the project has one maintainer. Recommendation: skip for now, add when it goes public.
- [x] D2. GitHub private vulnerability reporting (recommendation followed). It is only offered for PUBLIC repositories (GitHub Docs, checked 2026-12-21), so it is turned on when the repository is opened (spec 013 checklist): Settings, "Security and quality", Advanced Security. How to report security issues: GitHub private vulnerability reporting (no public issue). Recommendation: yes, it keeps reports private.

## Proposal
- `SECURITY.md`: supported version (latest `main`), private reporting, scope (path traversal, upload handling, zip bombs, command injection through book content, exposure of the port), and "for users": the app listens only on `127.0.0.1`, has no login, sends nothing out (no telemetry), models come from pinned sources, do not process books you have no right to use.
- `CONTRIBUTING.md`: how to run (`./run.sh`), tests, commit style (conventional commits), PRs in English, never commit books, PDFs or audio.
- Issue templates: bug report, feature request.
- GitHub Actions on every PR: `bash -n` and `shellcheck` on shell scripts; `ruff` and `pytest` on Python; Angular build and tests; `docker build` (no push). A small public domain or generated test text, never a real book.
- `.gitignore`: add `__pycache__/` (seen on 2026-12-21), `.env`, `node_modules/`, Angular build output.
- Credits: keep the `README.md` section up to date; when code is ever copied (not planned), keep its license notice and record it in `scripts/ENGINES.md`.

## GitHub security settings (checked in the GitHub Docs on 2026-12-21)
The repository is private on a personal account. What GitHub offers there:

| Feature | Private repository, free plan | Public repository |
|---|---|---|
| Dependency graph, Dependabot alerts, Dependabot security updates, Dependabot version updates | Available (the owner turned them on, 2026-12-21) | Available |
| Code scanning (CodeQL), Copilot Autofix, dependency review | Not available (needs the paid GitHub Code Security) | Free |
| Secret scanning, push protection | Not available (needs the paid GitHub Secret Protection) | Free |
| Private vulnerability reporting, repository security advisories | Not available | Available |

Free tools that work on a private repository, to run in CI instead (proposal, owner to confirm, each pinned and checked with skill `dependency-versions-and-cves`):
- Secrets: gitleaks (MIT) on the diff of every PR.
- Python code: `ruff` with the security rules (`S`, from flake8-bandit) when the backend exists.
- Dependencies: `pip-audit` and `npm audit --omit=dev`.
- Docker image: Trivy on the built image, and on the repository files (`trivy fs`).
- Dependabot: add `.github/dependabot.yml` for pip, npm, docker and github-actions when those manifests exist (PRs of specs 016 and 022).

## Acceptance criteria
- A PR with a syntax error in a script fails CI.
- `SECURITY.md` statements match the code (checked against spec 016 security list).
- No book material in the repository or in CI artifacts.

## Tasks
- [x] T1. `.gitignore` additions (`__pycache__/`, `.env`, `node_modules/`, Angular output, caches).
- [x] T2. `SECURITY.md`, `CONTRIBUTING.md`, issue templates, pull request template (no code of conduct yet, D1).
- [x] T3. CI workflow `.github/workflows/ci.yml` (first version: no tracked book material, `bash -n`, ShellCheck, `py_compile`, `node --check`; actions pinned by commit SHA, versions read from GitHub on 2026-12-21). Next: pytest, Angular tests, Docker build and Trivy when those exist.
- [x] T4. Owner answers spec 013 D1 (license); add `LICENSE`. MIT, the recommended default accepted by the owner on 2026-12-21.
- [x] T5. Add the free security checks above to CI as the code appears (gitleaks now; the rest with the backend, Docker and Angular PRs), and `.github/dependabot.yml`.

## Log
- 2026-12-21: spec created from the ideas the owner chose from ebook2audiobook.
- 2026-12-21: implemented T1 to T3. `run.sh` got a small ShellCheck fix (SC2337). ShellCheck clean on all scripts (run through the `koalaman/shellcheck` image). Owner still needs to enable private vulnerability reporting in the repository settings and decide the license (013 D1).
- 2026-12-21: checked the GitHub Docs: private vulnerability reporting and the code and secret scanning features are for public repositories; Dependabot works on private ones. Added the table, the free CI alternatives and T5. The earlier note that Secret Protection is free was wrong for a private repository.
- 2026-12-21: T4 and T5 done on branch `feat/docker-base-and-api`: `LICENSE` (MIT); CI jobs `secrets` (gitleaks v8.30.1 on the whole history), `api` (ruff with the `S` security rules, pytest, pip-audit), `web` (build, Vitest, `npm audit --audit-level=high`), `image` (build, UID and no book files check, Trivy 0.77.0 failing on HIGH or CRITICAL with a fix), compose validation and a check that no `.env` is tracked; `.github/dependabot.yml` (pip, npm, docker, docker-compose, github-actions). gitleaks run locally: 13 commits, no leaks.
- 2026-12-22: Dependabot merged `tokenizers` 1.0.0 (#5) and `mpmath` 1.4.1 (#4) into `requirements/kokoro.txt`, which conflict with `transformers` 5.27.1 and `sympy` 1.14.0; #6 (TypeScript 7, Angular 22 needs `>=6.0 <6.1`), #8 and #9 (`curated-*` 2.0.1, incompatible with `spacy-curated-transformers`) were closed with a comment. Fixes: CI step "Requirements still resolve together" (`uv pip compile requirements/image.in`, fails on the broken set), Dependabot ignores major versions for pip and npm (security updates are not affected). The 7 open security alerts were all in `requirements/piper.txt` and `requirements/ocr.txt`, removed in the same PR.
