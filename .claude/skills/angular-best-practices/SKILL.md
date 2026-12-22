---
name: angular-best-practices
description: >
  Angular rules for this project's web front end (spec 022): the official Angular
  AI guide (references/official-best-practices.md) plus this project's rules on
  security, accessibility, offline use, API access, tests and versions. Use
  whenever creating, changing, reviewing or testing anything in the Angular app
  (components, services, routes, forms, templates, styles, angular.json,
  package.json), and when the owner says "Angular", "front", "front-end", "tela",
  "interface", "componente".
---

# Angular best practices (this project)

Talk to the owner in Brazilian Portuguese; code, comments and docs in English (see `AGENTS.md`).

## 1. Follow the official guide first
Read `references/official-best-practices.md` (the Angular team's own rules for AI tools) and apply all of it: strict TypeScript, standalone components (default, do not write `standalone: true`), signals, `input()`/`output()`/`model()`, `computed()`, native control flow (`@if`, `@for`, `@switch`), `inject()`, lazy routes, `class`/`style` bindings instead of `ngClass`/`ngStyle`, Signal Forms (or Reactive forms), AXE and WCAG AA.

The guide matches Angular v22 (latest on npm when copied: `@angular/core` 22.3.4, 2026-12-21). Before creating the project or upgrading, check the current version and re-read https://angular.dev/ai/develop-with-ai: if a newer guide exists, re-download it into `references/` (skill `dependency-versions-and-cves` for the version check). When the Angular project is created, also check `ng generate ai-config` on https://angular.dev/cli/generate/ai-config and keep its output consistent with this skill.

## 2. Project rules on top of the guide
- **Where:** the Angular project lives in `web/` (spec 022). It is built in the Docker `web` stage and served by FastAPI; no Node at run time (spec 016).
- **Offline:** no fonts, icons, scripts or styles loaded from a CDN or any internet address at run time. Bundle everything (`npm` packages, files in `src/assets`).
- **API access:** one typed API client service per resource, using `HttpClient` with `withFetch()`. Base path `/api`, same origin. Every request that changes something sends the header token the backend requires (spec 016). Errors go through one interceptor that shows a readable message, never a raw stack.
- **Live progress:** one service wraps `EventSource('/api/events')` and exposes signals; reconnect on error; close on destroy.
- **Security (OWASP, skill `owasp-security`):** never use `bypassSecurityTrust*`, `innerHTML` with book text, or `eval`-like APIs. Book text is untrusted data: show it with interpolation or a text area, never as HTML. File uploads: check type and size in the page too, but the server decides. No secrets in the front end.
- **Language of the interface:** Portuguese first, all user-facing strings in one place (Angular i18n or a single strings file) so translation is possible later.
- **Look:** own CSS following spec 022 (numbered panels, light/dark/system theme). No heavy UI kit; Angular CDK is fine for accessibility helpers.
- **Dependencies:** add a package only when needed, pinned in `package-lock.json`; run the version and vulnerability check before adding it (skill `dependency-versions-and-cves`). `npm audit` with no high or critical issues before a PR.

## 3. Tests
- Unit tests for services and components with the test runner the Angular CLI sets up for the current version (check the official testing guide, https://angular.dev/guide/testing, at project creation; do not assume Karma or Jest).
- Test behavior, not implementation: render, interact, assert what the user sees.
- Mock the API with `HttpTestingController` or a fake service; no real backend in unit tests.
- End to end tests of the main flow (library, add book, review, generate, listen) with Playwright against the Docker stack, using a generated test text, never a real book.
- `ng build` and the tests run in CI (spec 021).

## 4. Before finishing a change
- `ng build` passes with no warnings you introduced.
- Tests pass; new behavior has a test.
- Keyboard works and focus is visible on what you changed; contrast checked in both themes.
- Report to the owner what was done and which of these checks ran.
