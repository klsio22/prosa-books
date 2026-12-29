# 013: Prepare the project to be opened on GitHub

Status: IN PROGRESS (2026-12-29). Repository `klsio22/prosa-books` is private and has an MIT license. Documentation review and isolated clean-install check passed. Removing the private book title and machine path from Git history and enabling the public-only repository settings remain open.
Depends on: nothing to plan; execute only when the owner asks
Where to run: project root

## Context
- The owner wants the project open on GitHub for future readers. The repository exists as `klsio22/prosa-books` and remains private until the owner approves publication.
- Claude files live in `.claude/` and go in the repository as project reference. Today: `.claude/CLAUDE.md`, which imports the root `AGENTS.md`.
- `.gitignore` excludes `books/`, legacy `livros/`, `.tmp/`, book media, `.env`, local worktrees and settings.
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
- [x] T1. Owner answers D1 to D5.
- [x] T2. Review the README and docs (2026-12-24).
- [x] T3. Create `LICENSE`.
- [x] T4. Scan for copyrighted material and personal data (2026-12-21: no book files in the index or history; no e-mail, home path or secret in tracked files).
- [x] T5. `main` with 6 commits by the owner's identity, no AI trailer (2026-12-21, commits `468fc18` to `943c76e`).
- [x] T6. Repository created by the owner and `main` pushed, private (2026-12-21, https://github.com/klsio22/audios-books). Public visibility waits for the clean-install check, historical cleanup and the public-only settings below.
- [ ] T7. Publish from a new repository with a clean history (owner, 2026-12-29): commit this branch, back up, remove the private book title and machine path from a separate copy, check it, rename the current repository to an archive that stays private, create a new private `prosa-books` and push the clean history. Each GitHub step needs its own approval.

## Before making the repository public (checklist, 2026-12-21)
- [x] Choose and add `LICENSE` (D1).
- [ ] Turn on **Private vulnerability reporting**: Settings, "Security and quality", Advanced Security, "Private vulnerability reporting", Enable. GitHub offers it only for public repositories, which is why it is not available now (GitHub Docs, "Configuring private vulnerability reporting for a repository"). `SECURITY.md` already explains the private phase.
- [ ] Turn on the features that are free for public repositories: code scanning (CodeQL), secret scanning, push protection, dependency review. See spec 021, section "GitHub security settings".
- [x] Run the clean install check in an isolated Docker project (2026-12-29).
- [x] Scan the current tracked files for book material and personal data and run Gitleaks (2026-12-29). Historical cleanup is tracked separately in T7.
- [ ] Remove the private book title and machine path from Git history (T7).
- [x] Review `README.md`, `SECURITY.md`, `CONTRIBUTING.md` (2026-12-24).
- [ ] Add a code of conduct when the repository becomes public (spec 021, D1).

## Risks
- Old commits survive a force push: GitHub keeps them in `refs/pull/*` (PRs 25 to 29 contain the private data). That is why the clean history goes to a new repository.
- A push from the old local folder would bring the old history into the new repository: work from a new clone.
- A book file committed by mistake: the scan and `git ls-files` exist for that.
- A code license incompatible with a dependency.

## Log
- 2026-12-21: spec created, no execution. Root `README.md` created.
- 2026-12-21: the agent made the first 6 commits at the owner's request (owner identity, no AI trailer); the owner created the private repository `klsio22/audios-books` and pushed `main`. Open: D1 (license, recommendation MIT), T2 (review docs before opening), T3 (LICENSE).
- 2026-12-21: private vulnerability reporting is not available on a private repository (checked in the GitHub Docs); moved to the public checklist above.
- 2026-12-24: the project was renamed to Prosa Books (owner's choice): repository `klsio22/prosa-books` (same repository, still private, old links redirect when logged in), Docker project `prosa-books`, page title and brand "Prosa Books". See the handoff task of this date.
- 2026-12-24: the owner confirmed the Git author email is public and should remain unchanged. The owner asked to remove the private book title and machine path from specs and history. No Git refs or remote visibility are changed in this phase.
- 2026-12-29: the owner chose a new repository instead of a force push, with the same name and all the commits (same authors, dates and messages, new hashes). PRs stay in the private archive.
