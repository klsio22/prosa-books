# 013: Prepare the project to be opened on GitHub

Status: IN PROGRESS (2026-12-21). Repository created and pushed as PRIVATE (`klsio22/audios-books`, renamed to `klsio22/prosa-books` on 2026-12-24). License MIT (D1). Still open: making it public. Owner (2026-12-22): stays private until the app is more refined; this is the last item of the backlog.
Depends on: nothing to plan; execute only when the owner asks
Where to run: project root

## Context
- The owner wants the project open on GitHub for future readers. Not now: no `git init`, `main` branch, commit or PR until the owner asks.
- The folder is not a git repository today.
- Claude files live in `.claude/` and go in the repository as project reference. Today: `.claude/CLAUDE.md`, which imports the root `AGENTS.md`.
- `.gitignore` already has `livros/`, `.tmp/`, `*.pdf`, `*.wav`, `*.mp3`, `.claude/worktrees/`, `.claude/settings.local.json`.
- A root `README.md` exists with a copyright notice.
- Owner rules for git: commits only with the owner's identity, no AI co-author; PRs (title, description, comments) in English.
- Project language (2026-12-21): docs, specs and handoff in English; chat with the owner in Portuguese.

## Goal
A repository ready to publish: no copyrighted material, with README, license and Claude reference files. Publishing itself waits for the owner.

## Out of scope
Creating the GitHub repository, branch, commit and PR.

## Owner decisions
- [x] D1. Code license: MIT (recommended default accepted by the owner, 2026-12-21; `LICENSE` added on branch `feat/docker-base-and-api`). Options were: MIT, Apache 2.0, GPL 3. Recommendation: MIT. Check the Piper and Kokoro licenses first (the project only calls them as programs).
- [x] D2. English (owner decision for all repository files, 2026-12-21). README language. Now English; Portuguese version optional (`README.pt-BR.md`).
- [x] D3. `audios-books`, private (owner created it, 2026-12-21). Repository name and visibility. Recommendation: start private, review, then open.
- [x] D4. Yes: specs are committed (2026-12-21). Keep `specs/` in the repository. Recommendation: yes (project record), after checking for personal data.
- [x] D5. Yes (owner, 2026-12-21: `livros` to `books`; scripts too, assumed by the agent, confirmed by "as demais pode seguir"). Rename Portuguese folder and script names to English (`livros`, `texto`, `gerar_livro.sh`...)? Recommendation: yes before opening, so international readers and AIs follow them.

## Proposal (when the owner asks)
1. Review `README.md`, `scripts/README.md` and `scripts/ENGINES.md`.
2. Create `LICENSE` (D1).
3. Check `.gitignore`.
4. Scan for copyrighted material and personal data (specs, logs, paths).
5. `git init` with `main`; check `git status` and `git ls-files` before the first commit.
6. First commit with the owner's identity, no AI trailer.
7. Create the GitHub repository and push `main`.
8. Before making the repository public, the clean install validation of spec 014 (T8 and T9) must pass: someone who clones the project must be able to install and run it using only the README.
9. Later work goes by branch and PR, in English.

## Acceptance criteria
- `git ls-files` lists no PDF, WAV, MP3, book text or `.tmp/`.
- README explains what it is, how to install, how to use and warns about copyright.
- LICENSE present. Owner approved D1 to D5.

## Tasks
- [ ] T1. Owner answers D1 to D5.
- [ ] T2. Review the README and docs.
- [x] T3. Create `LICENSE`.
- [x] T4. Scan for copyrighted material and personal data (2026-12-21: no book files in the index or history; no e-mail, home path or secret in tracked files).
- [x] T5. `main` with 6 commits by the owner's identity, no AI trailer (2026-12-21, commits `468fc18` to `943c76e`).
- [x] T6. Repository created by the owner and `main` pushed, private (2026-12-21, https://github.com/klsio22/audios-books). Making it public waits for D1, LICENSE and the clean install check (now `run.sh` with Docker, spec 016).

## Before making the repository public (checklist, 2026-12-21)
- [ ] Choose and add `LICENSE` (D1).
- [ ] Turn on **Private vulnerability reporting**: Settings, "Security and quality", Advanced Security, "Private vulnerability reporting", Enable. GitHub offers it only for public repositories, which is why it is not available now (GitHub Docs, "Configuring private vulnerability reporting for a repository"). `SECURITY.md` already explains the private phase.
- [ ] Turn on the features that are free for public repositories: code scanning (CodeQL), secret scanning, push protection, dependency review. See spec 021, section "GitHub security settings".
- [ ] Run the clean install check (Docker, spec 016) and a last scan for books and personal data.
- [ ] Review `README.md`, `SECURITY.md`, `CONTRIBUTING.md`.

## Risks
- A book file committed by mistake: the scan and `git ls-files` exist for that.
- A code license incompatible with a dependency.

## Log
- 2026-12-21: spec created, no execution. Root `README.md` created.
- 2026-12-21: the agent made the first 6 commits at the owner's request (owner identity, no AI trailer); the owner created the private repository `klsio22/audios-books` and pushed `main`. Open: D1 (license, recommendation MIT), T2 (review docs before opening), T3 (LICENSE).
- 2026-12-21: private vulnerability reporting is not available on a private repository (checked in the GitHub Docs); moved to the public checklist above.
- 2026-12-24: the project was renamed to Prosa Books (owner's choice): repository `klsio22/prosa-books` (same repository, still private, old links redirect when logged in), Docker project `prosa-books`, page title and brand "Prosa Books". See the handoff task of this date.
