# Python scripts: OWASP security checklist

For utility scripts (PDF, files, spreadsheets, automation, data processing) and small tools. Mapped to OWASP Top 10 2025 categories. Apply when creating a script from scratch, when adding a library, and before delivering.

## A03 Supply chain (libraries)
- Always use a virtual environment (`.venv` in the project); never `sudo pip` or install into the system Python. Create it with `uv venv --python 3.14` (uv-managed Python, receives patch updates automatically; never pin the patch like `3.14.11`) and install with `uv pip install -r requirements.txt`. If `uv` is missing, fall back to `python3 -m venv .venv`.
- Before adding a library: check the exact name on pypi.org (typosquatting), that it is maintained (recent release, known project) and that the standard library cannot do it.
- Pin versions in `requirements.txt` (`pypdf==5.4.0`, not `pypdf`). Install only with the user's "ok".
- Optional: `pip-audit -r requirements.txt` for known vulnerabilities (ask before installing `pip-audit`).

## A05 Injection (commands and code)
- `subprocess.run([...], check=True)` with a **list** of arguments; never `shell=True`, `os.system` or `os.popen` with values built from input or file names.
- Never `eval`/`exec` on input, file content or model output.
- File names with spaces or special characters are passed as list items, never interpolated into a shell string.

## A01 Access control (paths and files)
- Resolve paths and keep them inside the intended folder: `p = (base / name).resolve(); p.is_relative_to(base.resolve())` (path traversal).
- Never overwrite the input file by default; write to a new output file or folder and say where.
- Temporary files via `tempfile` (`TemporaryDirectory`, `NamedTemporaryFile`), never fixed names in `/tmp`.
- Archives: before extracting `zipfile`/`tarfile`, reject members with absolute paths or `..` (zip slip); with `tarfile` use `extractall(filter="data")`.
- Files with sensitive content created with restrictive permissions (`os.open(..., 0o600)` or `chmod 600`).

## A08 Integrity (untrusted data)
- Never `pickle`/`shelve`/`marshal` for data from outside.
- YAML with `yaml.safe_load`, never `yaml.load` without `SafeLoader`.
- XML from outside with `defusedxml`, not `xml.etree` directly.
- Downloaded files: check checksum when the source publishes one.

## A04 Cryptography and secrets
- Secrets (tokens, passwords, API keys) from environment variables or a `.env` ignored by git; never hard-coded, never printed, never in logs or output files.
- Random tokens with `secrets` (not `random`). Hashing with `hashlib.sha256` for integrity; passwords only with `argon2`/`bcrypt`/`hashlib.scrypt`.

## A02 Configuration (network)
- `requests`/`httpx` always with `timeout=`; never `verify=False`.
- Only `https://` URLs from known sources; validate URLs that come from input (SSRF) before fetching.

## A10 Exceptional conditions
- Catch specific exceptions (`FileNotFoundError`, `PdfReadError`), not bare `except:`; on error, stop with a clear message and a non-zero exit code (`sys.exit(1)`), without leaving half-written output (write to a temp file, then rename).
- Validate inputs at the start (file exists, extension/type expected, size reasonable) and fail early.

## A09 Logging
- Print progress and errors without personal data (CPF, e-mail) or secrets; mask when needed.

## Static analysis with bandit (always for new scripts)

Installed for the user in `~/.local/share/venvs/bandit` (command `bandit` in `~/.local/bin`). If missing, ask before installing.

```bash
bandit -q script.py            # one file (quiet: only findings)
bandit -q -r scripts/          # whole folder
bandit -q -ll -r scripts/      # only MEDIUM and HIGH severity
```

How to handle findings:
- **HIGH/MEDIUM**: fix before delivering, unless clearly a false positive (explain why).
- **LOW**: read each one; fix real issues; for intentional ones (e.g. `subprocess` with a fixed argument list, `try/except/pass` that must never fail), keep the code and explain in the report. Use `# nosec BXXX  # reason` only with the user's "ok".
- bandit is triage, not proof: still go through this checklist by hand.

## What to tell the user at the end (pt-BR)

Always finish a new script with:
1. Which checklist items applied and how they were handled.
2. The bandit result (number of findings by severity, and what was done with each).
3. How to run it manually, step by step: activate the venv, install requirements, the exact command with an example, where the output goes, and the bandit command to re-check it.
