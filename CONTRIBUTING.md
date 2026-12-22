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
2. Branch from `main`, for example `feat/epub-extractor`.
3. Make small, focused commits using [Conventional Commits](https://www.conventionalcommits.org/): `feat(text): ...`, `fix(audio): ...`, `docs(specs): ...`, `chore: ...`.
4. Run the checks (below) and write or update tests.
5. Open a pull request into `main` and fill in the template. Keep it to one idea.

## Checks

At the moment (before the Docker and Angular work, specs 016 and 022):

```bash
bash -n scripts/*.sh run.sh                      # shell syntax
python3 -m py_compile scripts/*.py               # Python syntax
node --check src/app.js                          # JavaScript syntax
```

The same checks run on every pull request (`.github/workflows/ci.yml`). When the new app lands, `./run.sh test` will run the full suite (pytest for the API, the Angular tests and an end to end test); see `specs/023-testing-strategy` once it exists.

## Adding a dependency

Pick the latest stable version from the official source, check it for known vulnerabilities, and record it in `scripts/ENGINES.md` (see `.claude/skills/dependency-versions-and-cves`). Avoid AGPL libraries.

## Reporting a security problem

Do not use a public issue. See [SECURITY.md](SECURITY.md).
