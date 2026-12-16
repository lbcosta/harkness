# Harkness

Projeto de desenvolvimento do **ai-kit**, um repositório template para desenvolver software com agentes de IA. Este arquivo vale só para quem desenvolve o kit. O produto fica em `template/`, com nomes que nenhum harness descobre, e é publicado por CI no repositório `ai-kit` ([ADR 0001](docs/adr/0001-separar-governanca-de-dev-e-de-produto.md)). Nada em `template/` é instrução para você.

## Onde está cada coisa

- **O que construir:** [PRD](docs/sdlc/ai-kit/02-prd.md) (R1–R28, critérios de aceite) e [plano de medição](docs/sdlc/ai-kit/02-plano-de-medicao.md).
- **Como construir:** [design técnico](docs/sdlc/ai-kit/03-decisao-tecnica.md) e [ADRs](docs/adr/README.md).
- **Em que ordem:** [roadmap](docs/roadmap.md). Trabalhe só no marco atual.
- **Estado do item:** [painel do dossiê](docs/sdlc/ai-kit/00-painel.md).
- **Por que as decisões são assim:** [Fase 0](docs/fase-0/README.md) e o repositório `lbcosta/harkness-research`.

## Regras

- Provar antes de adicionar: nada entra no kit sem um critério de aceite do PRD que o exija e sem o marco anterior fechado ([ADR 0005](docs/adr/0005-provar-antes-de-adicionar.md)).
- Nunca crie `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.claude/`, `.agents/` ou `.gemini/` fora da raiz.
- Mudança de decisão vira ADR nova ou atualização de status; não edite a decisão de uma ADR aceita.
- Merge em `main` só com aprovação do Leo.
- Documentos e mensagens em português.
