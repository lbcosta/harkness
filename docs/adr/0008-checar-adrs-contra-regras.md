# 0008. Checar ADRs contra as regras em vigor

- **Status:** aceito (2026-12-16, Leo: C18)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C18; deriva de ADRs nos quatro repositórios (retrospectiva, passo 1).

## Decisão
O CI do Harkness falha quando um documento normativo (`AGENTS.md`, PRD, `template/`) cita uma ADR com status `substituído`. Vale só para o Harkness; o ai-kit não leva essa checagem no MVP.
