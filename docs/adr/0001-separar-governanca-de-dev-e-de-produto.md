# 0001. Separar a governança de desenvolvimento da do produto

- **Status:** aceito (2026-12-16, Leo: D8 e C1)
- **Origem:** `lbcosta/harkness-research`, `research/01-landscape/decisoes.md` (D8); [reconciliação](../fase-0/04-reconciliacao.md) C1, C9.

## Contexto
No ai-kit antigo, o `AGENTS.md` da raiz era o produto. Os agentes que desenvolviam o kit o liam como instrução para si. Os dois templates anteriores misturaram as duas governanças (retrospectiva, passo 1).

## Decisão
1. A raiz do Harkness (`AGENTS.md`, `CLAUDE.md`) vale só para quem desenvolve o kit.
2. O produto fica em `template/`, com nomes que nenhum harness descobre (`AGENTS.md.tmpl`, `claude/` em vez de `.claude/`, `SKILL.md.tmpl`).
3. Um workflow publica `template/` no repositório `ai-kit` (GitHub Template repository), aplicando o mapa `template/PUBLICAR.toml`. Ninguém edita o `ai-kit` à mão.
4. Uma checagem de CI falha se algum destes nomes aparecer fora da raiz: `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `SKILL.md`, `.claude/`, `.agents/`, `.gemini/`, `.github/copilot-instructions.md`. A lista cresce quando entrar outro harness.

## Consequências
Duas cópias do produto existem (fonte em `template/`, artefato no `ai-kit`). Testar o produto exige publicar ou simular a publicação num diretório temporário.
