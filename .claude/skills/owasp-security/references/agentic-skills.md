# OWASP Agentic Skills Top 10: checklist for skills, agents, hooks and MCP

Source: https://github.com/OWASP/www-project-agentic-skills-top-10 (version 1.0, 2026 edition, CC BY-SA 4.0; checked 13/12/2026). This is a short summary written for this setup (Claude Code `~/.claude`, Copilot `~/.copilot`, project `.claude/`, `.github/`), not a copy of the official checklist.

Scope: `SKILL.md` files, agent files (`.agent.md`, `.claude/agents/`), instructions (`CLAUDE.md`, `AGENTS.md`, `copilot-instructions.md`), hooks (`settings.json` hooks, `~/.copilot/hooks/`), MCP servers and plugins.

## AST01 Malicious Skills
- Origin known (written by the user, or URL + commit recorded). Whole body read, not just the description.
- No encoded payloads, no download piped to a shell, no credential access unrelated to the skill's purpose.
- Does not write to identity/config files (`CLAUDE.md`, `MEMORY.md`, `AGENTS.md`, settings) unless that is its stated job.

## AST02 Supply Chain Compromise
- Third-party skills/agents/MCP servers pinned to a version/commit; installed from the original source, not a mirror.

## AST03 Over-Privileged Skills
- `tools:`/`allowed-tools` minimal; read-only skills do not get write or shell tools; hooks do not need sudo.

## AST04 Insecure Metadata
- `name`/`description` honest and specific; no misleading triggers that make it run in unrelated tasks.

## AST05 Untrusted External Instructions
- The skill does not fetch instructions from URLs at runtime; external content is treated as data.

## AST06 Weak Isolation
- Downloads and untrusted files go to an empty, separate folder; scripts are not run from inside downloaded folders; Python with `-I`.

## AST07 Update Drift
- Changes to skills/agents/hooks are reviewed (git diff in `~/.claude` / `~/.copilot` repos); upstream updates re-read before adopting.

## AST08 Poor Scanning
- Automated scans (secrets, pipe-to-shell, base64) are only triage; a human/agent reads the content.

## AST09 No Governance
- Inventory of installed skills/agents/hooks/MCP exists (README of `~/.claude` and `~/.copilot`); unused ones removed.

## AST10 Cross-Platform Reuse
- A skill shared between tools (Claude, Copilot, Codex) is checked for each tool's semantics: different tool names, hook formats and permission models.
