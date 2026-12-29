# Execution checklist

## Approved plan

- [x] 1. Continue on `docs/public-readiness` and finish the approved documentation review. Remove the personal path and the private book title from `specs/HANDOFF.md` and `specs/029-conversion-queue/spec.md`. Update the specs and index. Preserve the SSH command and copyright and license attributions.
- [x] 2. Run a clean installation in `.tmp/public-readiness/clone` with an isolated Docker project and port. Verify the API, then remove only this clone and its temporary volumes.
- [x] 3. Run the privacy checks and Gitleaks. Record in `specs/HANDOFF.md` that the private book title was found in four commits and the machine path in two (corrected on 2026-12-29: the first count missed the variant with hyphens).
- [ ] 4. Do not rewrite Git refs in this phase. After the owner reviews the changes and requests recording them, prepare a history rewrite with `git-filter-repo` 2.47.0, report the affected refs, and request separate approval before any force push.

Out of scope: changing Git author or committer emails, rewriting Git refs in this phase, force-pushing, committing, changing GitHub settings or repository visibility.
