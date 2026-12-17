# 0011. Isolamento mínimo no laço do kit; só o kit faz push e merge

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C21 (IDE-03); PRD R30, R27, CA29. Exceção a D1 (`research/01-landscape/decisoes.md`, no `lbcosta/harkness-research`).

## Contexto
D1 deixa sandbox e restrições como recomendação. No laço do `kit`, os agentes rodam sem ninguém olhando, e o design técnico não dizia quem faz push e merge.

## Decisão
- No laço do `kit`, o isolamento mínimo é regra: sandbox nativo do Claude Code ligado; ferramentas permitidas declaradas por etapa em `route.toml`; verificador sem ferramenta de escrita; nenhum agente com permissão de push, PR ou merge.
- Commit final, push, PR, merge e issues são feitos pelo `kit`, com o `gh` autenticado na máquina.
- No uso interativo, fora do laço, D1 continua recomendação.

## Consequências
Um agente que sai do roteiro não consegue integrar nada. Se o AGY não puder ser restrito a leitura (spike S1), o `kit` o roda numa cópia descartável da branch e ignora qualquer escrita, e isso volta ao Leo como risco.
