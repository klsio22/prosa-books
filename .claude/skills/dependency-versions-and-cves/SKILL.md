---
name: dependency-versions-and-cves
description: >
  Choose and check versions of anything the project depends on (Docker base
  images, Python, PostgreSQL, Node, Angular, npm and PyPI packages, system
  packages, AI models): take the latest stable version from the official
  source, confirm it is still supported, search for recent security issues
  (OSV.dev, GitHub Advisory Database, NVD), scan images with Trivy, and record
  the choice. Use before adding or upgrading any dependency or image, before
  each PR that changes one, and when the owner says "versão mais recente",
  "atualizar", "falha de segurança", "CVE", "vulnerabilidade", "está desatualizado?".
---

# Dependency versions and known vulnerabilities

Talk to the owner in Brazilian Portuguese; records in English. Never pick a version from memory: always read it from the source at the time of the change, and write the date.

## 1. Find the latest stable version (official sources only)
| Kind | Where to read it |
|---|---|
| Docker official image | Docker Hub tags (`https://hub.docker.com/_/<image>/tags`) and the image's GitHub "official-images" library file |
| Python package | `https://pypi.org/pypi/<package>/json` (`info.version`; skip pre releases) |
| npm package (Angular) | `https://registry.npmjs.org/<package>/latest` |
| Python, Node, PostgreSQL, Angular lines | `https://endoflife.date/api/<product>.json` (support and security end dates) plus the project's own release page |
| GitHub project or model | its releases page (`gh api repos/<owner>/<repo>/releases/latest`) |
| Debian packages in the image | the base image's distribution (`apt-cache policy` inside the image) |

Rules:
- Use the newest **patch** of a **supported** line. Prefer an LTS line when the product has one (Node, PostgreSQL major lines, Angular active LTS) unless a feature needs the newest major.
- Avoid a release published in the last few days unless it is a security fix; give the ecosystem time to report regressions.
- Respect hard limits of this project: Python 3.12 for Kokoro (it does not install on 3.14); CPU PyTorch by default.
- Check the license of anything new (record it); avoid AGPL libraries (for example PyMuPDF) in this project.

## 2. Search for known vulnerabilities
For each chosen version, before using it:
- **OSV.dev** (covers PyPI, npm, Debian and GitHub advisories):
  `curl -s https://api.osv.dev/v1/query -d '{"package":{"name":"<name>","ecosystem":"PyPI"},"version":"<version>"}'` (ecosystem `npm` for npm packages).
- **GitHub Advisory Database**: `gh api "/advisories?ecosystem=pip&affects=<name>@<version>"` (or `npm`).
- **NVD** for products without a package ecosystem (PostgreSQL, ffmpeg, tesseract): https://nvd.nist.gov/vuln/search, and the product's own security page (for example https://www.postgresql.org/support/security/).
- **Recent issues:** also look at advisories published in the last 90 days for the product, even if they target another version, to know whether the line you chose is affected.
- **Whole project:** `pip-audit -r <requirements file>` and `npm audit --omit=dev` (run them through a container if they are not installed, for example `docker run --rm -v "$PWD":/src -w /src python:3.12-slim sh -c "pip install pip-audit && pip-audit -r requirements/api.txt"`).
- **Images:** scan the built image with Trivy (skill `docker-best-practices`, section 3).

Decision rule: a HIGH or CRITICAL issue that affects the chosen version and has a fixed version means "use the fixed version". An issue without a fix is reported to the owner with its risk for this app (local only, `127.0.0.1`), and the owner decides.

## 3. Record
In `scripts/ENGINES.md`, for every runtime dependency and image: name, version (and image digest), license, source link, date checked, and the vulnerability check result ("no known issues on 2026-12-21" or the issue ids and why they are accepted). In the PR description, list what changed and the check results.

## 4. Report to the owner
Before changing a version, show the owner (pt-BR): current version, proposed version, why (support, fix, feature), the vulnerability check result and the sources. Wait for the "ok" (global rule: confirm before acting).
