# Security policy

This is a local tool: it runs on your own computer and works with books you own. This page says what it does to protect you, what it does not do, and how to report a problem.

## Supported versions

Only the latest commit on `main` receives security fixes. There are no releases yet.

## Reporting a vulnerability

Do not open a public issue for a vulnerability.

- **While the repository is private** (today), only invited people can see it. Tell the owner directly.
- **When the repository is public**, use GitHub private vulnerability reporting: open the **Security** tab (or **Advisories**) and choose **Report a vulnerability**. GitHub only offers this feature on public repositories, so the owner turns it on the day the repository is opened (spec 013).

Please include:
- what you did, step by step, and what happened;
- the version (commit) and how you run the project (Docker or not);
- the impact: what an attacker can do and what they need first (local access, a crafted file, access to the port).

Do not attach copyrighted books, personal data or secrets. Use public domain texts or your own test files.

This is a personal project maintained by one person, without a bug bounty. Reports are answered as soon as possible, and a fix is credited in the pull request unless you prefer not to be named.

## What is in scope

- Path traversal or reading and writing files outside `books/` through names, uploads or API paths.
- Code execution through crafted input: PDF, EPUB (a zip file), text, file names.
- Zip bombs and malicious archives in EPUB uploads.
- The web page or API reachable from outside this computer.
- Leaking secrets (database password, tokens) in logs or the page.
- Dockerfile, compose files and scripts of this repository.

## What is out of scope

- Vulnerabilities in third party software (Kokoro, PyTorch, tesseract, ffmpeg, Angular, FastAPI, PostgreSQL, Docker): report them to those projects. Tell us if this project uses them in a vulnerable way or pins an affected version.
- Slowness or crashes caused by a very large book on your own machine.
- Misuse of the tool with books you have no right to use. See the copyright warning in the [README](README.md).

## Security notes for users

- **The page listens only on `127.0.0.1`.** Other computers on your network cannot open it. Do not change this to `0.0.0.0` or expose the port to the internet: there is no login.
- **Nothing is sent to the internet** while you work: no telemetry and no crash reports. The only downloads are the voice models and packages the first time you set up (from Hugging Face, PyPI and the Docker registries).
- **Your books stay in `books/`** (ignored by git). Never commit books, texts or audio.
- **Models:** only models from pinned, known sources are loaded. Model files can contain code that runs when they are loaded, so do not add models from unknown places.
- **Docker:** the containers run as a normal user, not as root. The database has no published port. The database password lives in `.env`, which git ignores.
- **Dependencies:** versions are checked for known vulnerabilities before they are added (see `scripts/ENGINES.md`).

The current first version of the interface (before the Docker setup of [spec 016](specs/016-app-architecture/spec.md)) is a local Python server that already follows the same rules: only `127.0.0.1`, only allowed `Host` values, JSON only for changes, and every path checked to stay inside `livros/`.
