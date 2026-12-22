---
name: spec
description: >
  Create and maintain specs in specs/NNN-slug/spec.md for long projects: the plan
  for each subject before executing, and the record of what was done and decided,
  so the next chat or agent knows where things stopped. Context with checked
  facts, goal, out of scope, owner decisions, acceptance criteria, tasks and log.
  Use when the user asks for "spec", "plano de desenvolvimento", "planejar antes
  de executar", "anotar o que foi feito", when starting a big project, or when a
  task has several fronts to solve one by one. Do not use for small tasks or
  simple projects.
---

# Spec

**Language:** talk to the user in Brazilian Portuguese (pt-BR). Spec files and the index are written in pt-BR (the templates below), because the user reads them.

A spec is the plan for one subject, written before touching code or documents, and the memory of what was done on it. It is for long projects whose work spans several chats. Small tasks do not need a spec.

## Where it lives

- `specs/README.md`: index with execution order and status of each spec.
- `specs/NNN-slug/spec.md`: one spec per subject. `NNN` with 3 digits, slug in kebab-case without accents.
- Spec attachments (tables, drafts, test results) in the same folder.
- `specs/NNN-slug/execucao.en.md`: English execution checklist, created after the owner approves the spec (the spec itself stays in pt-BR).
- `specs/HANDOFF.md`: where each task stopped and how to continue (skill `handoff`).
- **Git:** in the user's own projects, `specs/` is versioned with the code. In someone else's or a company's repository, add `specs/` to `.git/info/exclude` and do not mention it in PRs or repo docs. When unsure, ask when creating the first spec.

A global SessionStart hook (`~/.claude/skills/spec/scripts/status.sh`; Copilot: `~/.copilot/hooks/specs-status.json`) reads `specs/` from the open project and shows the handoff "Agora" section, each spec's status and open items to every new chat. Projects without `specs/` show nothing.

## Spec template (pt-BR)

```markdown
# NNN: Título curto

Status: RASCUNHO | EM DECISÃO | PRONTA | EM EXECUÇÃO | OK (dd/mm/aaaa)
Depende de: NNN (ou "nada")
Onde executar: pasta, branch ou worktree

## Contexto
Fatos conferidos, com a fonte (arquivo, comando, link). Sem suposição.

## Objetivo
O que fica pronto no fim, em uma ou duas frases.

## Fora do escopo
O que esta spec não resolve (e qual spec resolve, se houver).

## Decisões do dono
Perguntas que só o dono responde. Cada uma com opções e uma recomendação.
- [ ] D1. Pergunta? Opções: A, B. Recomendação: A, porque...

## Proposta
A solução, com números quando houver (simulação, marcada como tal).

## Critérios de aceite
Lista conferível: o que precisa ser verdade para fechar a spec.

## Tarefas
- [ ] T1. Passo pequeno, com o arquivo ou comando.

## Riscos
O que pode dar errado e o que fazer.

## Registro
Data (dd/mm/aaaa) e o que foi feito ou decidido. Curto: decisões e marcos, sem diário.
```

## Index template (`specs/README.md`, pt-BR)

```markdown
# Specs

| Spec | Assunto | Status | Depende de |
|---|---|---|---|
| 001-slug | Uma linha | EM EXECUÇÃO (13/12/2026) | nada |
```

## How to work

1. Gather facts before writing: read files, run read-only commands. Every number in a spec has a source.
2. One subject per spec. If a spec mixes two deliverables, split it.
3. Write owner decisions as closed questions with a recommendation. Do not execute anything that depends on an open decision.
4. Update the index (`specs/README.md`) with order and status.
5. Execute only when the owner says which spec, with decisions answered. Before executing, translate the approved tasks into `specs/NNN-slug/execucao.en.md` (English execution checklist, same steps/files/commands, nothing added; see `confirm-before-acting`). Any agent (Claude, Copilot, others) executes from that file. While executing, check off tasks in both files and add to the log.
6. When closing, move the result to its final place (docs, README, code) and set `Status: OK`.
7. Whenever a step ends or a spec changes: immediately update its `Status:` line (with the date), mark `[x]` on what is done, keep `- [ ]` only for what is open, and update the spec's row in the index. What is not written there, the next chat does not know.
8. At the end of each task, finished or not, record it in `specs/HANDOFF.md` in detail (skill `handoff`). The spec holds the plan and decisions; the handoff holds where it stopped and how to continue.

## Rules

- Spec content in pt-BR with accents, no emoji. Status as text.
- No passwords, tokens, signed links, sharing links or personal data in specs.
- Specs are internal: they may contain questions and hypotheses, as long as they are marked as such.
- Project-specific rules (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/`) also apply inside specs.
