# 0003. Medir as mudanças reais, no repositório

- **Status:** aceito (2026-12-16, Leo: C6, C7); nomes em inglês pela [ADR 0012](0012-ai-kit-em-ingles.md)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C6, C7; D5; questões em aberto 1 e 2 de `decisoes.md`.

## Contexto
D5 pede custo e sucesso por par modelo-harness. A única medição real (rpf) leu transcrições locais; o oroboros, na nuvem, ficou sem medição.

## Decisão
- No MVP, o kit mede as mudanças reais do projeto (M1–M4), não um benchmark. Responde à questão 1 de `decisoes.md`.
- A fonte é o uso que cada chamada headless reporta. O kit grava `mudancas/NNN/metricas.json` com tokens, custo a preço de lista, modelo, versão do harness, papel e tentativas, e o arquivo vai no PR.
- A medição não gasta chamada de modelo a mais. Responde à questão 2.
- O benchmark controlado, com repetições sobre mudanças já fechadas, é um marco posterior do roadmap.

## Consequências
A comparação entre pares modelo-harness é observacional e fica marcada como indicativa no relatório. Sem prompts nem segredos nos registros (PRD, restrições).
