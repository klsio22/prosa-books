# Contributing

Thank you for your interest. This project turns books into audiobooks on your own computer. Read the [README](README.md) first.

## Ground rules

- **Never commit books.** No PDF, EPUB, extracted text or audio of books (the folders `books/`, `livros/` and `.tmp/` are ignored on purpose). Tests use generated text or public domain texts.
- Everything in the repository is written in English: code comments, docs, specs, commit messages and pull requests.
- Follow the security rules in [SECURITY.md](SECURITY.md) and the skill `.claude/skills/owasp-security`.

## How the work is organized

- Plans live in `specs/` (index: `specs/README.md`). One spec per subject, with decisions, tasks and a log.
- `specs/HANDOFF.md` says where the work stopped. Read its "Now" section before starting and add an entry when you finish.
- Project skills for AI assistants are in `.claude/skills/`; they are plain Markdown, so people can read them too.

## Making a change

1. Open an issue, or pick a task from a spec.
2. Branch from `develop`, for example `feat/epub-extractor`. Branch flow (owner's decision, 2026-12-22): feature branches open pull requests into `develop`; when `develop` is tested and stable, it is merged into `main`. The pull request title is the branch name.
3. Make small, focused commits using [Conventional Commits](https://www.conventionalcommits.org/): `feat(text): ...`, `fix(audio): ...`, `docs(specs): ...`, `chore: ...`.
4. Run the checks (below) and write or update tests.
5. Open a pull request into `develop` and fill in the template. Keep it to one idea.

## Checks

```bash
bash -n scripts/*.sh run.sh                      # shell syntax
python3 -m py_compile scripts/*.py               # Python syntax

# API (Python 3.12; any virtual environment)
pip install --require-hashes -r requirements/api.txt -r requirements/dev.txt
(cd api && ruff check . && ruff format --check . && pytest -q)

# Angular page
(cd web && npm ci && npx ng build && npx ng test --watch=false && npm audit --audit-level=high)

# Image
docker build --target app -t prosa-books-app:local .
```

The same checks run on every pull request (`.github/workflows/ci.yml`), plus gitleaks on the whole history and a Trivy scan of the image (HIGH or CRITICAL issues with a fix fail the build). The CI runs API and web unit tests; browser end-to-end tests are not currently part of CI.

## Adding a dependency

Pick the latest stable version from the official source, check it for known vulnerabilities, and record it in `scripts/ENGINES.md` (see `.claude/skills/dependency-versions-and-cves`). Avoid AGPL libraries.

## Reporting a security problem

Do not use a public issue. See [SECURITY.md](SECURITY.md).
