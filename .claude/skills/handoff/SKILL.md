---
name: handoff
description: >
  Maintain specs/HANDOFF.md, the baton pass between agents (Claude or any other
  AI) in long projects: at the end of each task, record whether it is CONCLUÍDA,
  PARCIAL or NÃO CONCLUÍDA, what was done in detail (files, commits, commands),
  how it was checked and what is left, so the next chat or agent can continue
  without asking. Use when finishing or interrupting a spec task, before ending
  a session, when context is close to the limit, or when the user says
  "handoff", "passagem", "anota o que foi feito", "deixa pronto para o próximo
  agente". When starting work in a project with specs/HANDOFF.md, read it first.
---

# Handoff

**Language:** talk to the user in Brazilian Portuguese (pt-BR). `HANDOFF.md` content is written in pt-BR (template below), because the user reads it too.

`specs/HANDOFF.md` is the first thing the next agent reads. The spec says **what** to do and in which order; the handoff says **where it stopped and how**, task by task. It only exists in long projects that already use the `spec` skill.

## Any AI, not only Claude

The next agent may be Claude, Codex, Copilot, Cursor, Gemini or another. Therefore:

- The file is plain Markdown and **self-explanatory**: its top has the usage rules ("Como usar este arquivo" block in the template). Whoever opens it knows how to read and update it without knowing this skill.
- Nothing in the file depends on Claude: no mention of skills, hooks, `/` commands or tools of a specific agent.
- When creating the handoff, make sure the project points to it:
  - `AGENTS.md` at the root (read by Codex, Copilot, Cursor, Gemini and others): create it or append the block below, without deleting existing content.
  - `CLAUDE.md`: if missing, create it with only the line `@AGENTS.md`; if it exists and does not import `AGENTS.md`, append that line.
  - In someone else's or a company's repository, add new `AGENTS.md` and `CLAUDE.md` to `.git/info/exclude`, like `specs/`.

`AGENTS.md` block (pt-BR):

```markdown
## Passagem entre agentes

Este projeto usa `specs/` para planos e `specs/HANDOFF.md` para a passagem entre agentes.
1. Antes de qualquer trabalho, leia `specs/HANDOFF.md` (seção "Agora") e `specs/README.md`.
2. Ao terminar ou interromper cada task, registre no topo de "Tasks" do `specs/HANDOFF.md`, no formato descrito no próprio arquivo, e atualize "Agora".
3. Marque a task na spec (`specs/NNN-slug/spec.md`) e a linha `Status:` dela.
```

## When to update

- At the end of each task (`T1`, `T2`… of a spec), finished or not. Right away, not at the end of the day.
- When a task is interrupted (error, pending decision, missing data from the owner).
- Before ending the session or when context is close to the limit.
- When starting: read `specs/HANDOFF.md` and `specs/README.md` before anything else. The session-start hook shows the "Agora" section.

## Template (pt-BR)

```markdown
# Handoff

Atualizado em dd/mm/aaaa hh:mm por <agente/modelo>. Próximo agente: ler este arquivo e specs/README.md.

> **Como usar este arquivo** (vale para qualquer IA ou pessoa)
> - Ler "Agora" antes de começar. Não refazer task CONCLUÍDA.
> - Ao terminar ou interromper uma task: nova entrada no topo de "Tasks" no formato abaixo, e atualizar "Agora" e a data acima.
> - Status: CONCLUÍDA (feita e conferida), PARCIAL (diz o que falta), NÃO CONCLUÍDA (diz por quê).
> - Detalhe suficiente para continuar sem perguntar: arquivos, branch, commit, comando e resultado. Só fatos conferidos.
> - Marcar a task também na spec (`specs/NNN-slug/spec.md`).

## Agora
- Em andamento: 001/T3, Título curto (PARCIAL)
- Próximo passo: o comando ou ação exata para continuar.
- Bloqueado por: decisão D2 da spec 001 (ou "nada").
- Não mexer: o que o próximo agente não pode tocar e por quê (ou "nada").

## Tasks

### dd/mm/aaaa · 001/T3 · Título curto · PARCIAL · <agente/modelo>
- Feito: o que mudou, em frases curtas.
- Arquivos: `caminho/arquivo` (o que mudou nele).
- Commits/branch: `abc1234` em `feat/x` (ou "sem commit, no working tree").
- Como conferi: comando rodado e resultado (ex.: `npm test`, 42 passando).
- Falta: o que ficou aberto, com o motivo.
- Atenção: armadilha que o próximo agente precisa saber (ou omitir a linha).

### dd/mm/aaaa · 001/T2 · Título curto · CONCLUÍDA · <agente/modelo>
- Feito: ...
- Arquivos: ...
- Commits/branch: ...
- Como conferi: ...
- Falta: nada.
```

## Task status

- **CONCLUÍDA**: done and checked (test, command or reading). Without a check it is not CONCLUÍDA: it is PARCIAL.
- **PARCIAL**: partly done; the `Falta` line says exactly what.
- **NÃO CONCLUÍDA**: started and did not move, or was abandoned; `Falta` or `Atenção` says why.

## Rules

1. New entry at the **top** of "Tasks". Always update "Agora" together.
2. Enough detail for the next agent to continue without asking: file path, branch name, commit hash, exact command. Never "ajustei umas coisas".
3. Only checked facts. Hypotheses are marked as hypotheses.
4. Mark the same task in the spec (`[x]` only if CONCLUÍDA) and update the spec's `Status:` line and the index, as the `spec` skill says.
5. When a spec closes (`Status: OK`), summarize its entries in one or two lines in the spec's Registro and delete them from the handoff. The handoff keeps only what is alive; history lives in the spec and in git.
6. No passwords, tokens, signed links or personal data.
7. Content in pt-BR, no emoji.
8. Record which agent/model did the task (e.g. Claude Opus 5.5, Codex), to know where each change came from.
9. When reading a handoff written by another AI, verify what it marked as CONCLUÍDA before building on top of it.
