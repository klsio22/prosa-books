# 013: Prepare the project to be opened on GitHub

Status: DRAFT (2026-12-21)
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
- [ ] D1. Code license. Options: MIT, Apache 2.0, GPL 3. Recommendation: MIT. Check the Piper and Kokoro licenses first (the project only calls them as programs).
- [ ] D2. README language. Now English; Portuguese version optional (`README.pt-BR.md`).
- [ ] D3. Repository name and visibility. Recommendation: start private, review, then open.
- [ ] D4. Keep `specs/` in the repository. Recommendation: yes (project record), after checking for personal data.
- [ ] D5. Rename Portuguese folder and script names to English (`livros`, `texto`, `gerar_livro.sh`...)? Recommendation: yes before opening, so international readers and AIs follow them.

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
- [ ] T3. Create `LICENSE`.
- [ ] T4. Scan for copyrighted material and personal data.
- [ ] T5. `git init`, `main`, first commit (only when asked).
- [ ] T6. Create the GitHub repository and publish (only when asked).

## Risks
- A book file committed by mistake: the scan and `git ls-files` exist for that.
- A code license incompatible with a dependency.

## Log
- 2026-12-21: spec created, no execution. Root `README.md` created.
