# 0006. O humano aprova a spec

- **Status:** aceito (2026-12-16, Leo: C16); complementada pela [ADR 0009](0009-parar-antes-do-merge-por-caminho.md); nomes em inglês pela [ADR 0012](0012-ai-kit-em-ingles.md)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C16; esclarecimento do Leo sobre o oroboros (retrospectiva, passo 1, seção 0).

## Contexto
O oroboros tinha governança de agentes forte, mas nenhuma revisão humana, e a aplicação ficou com desempenho ruim. Ler um diff a cada mudança custa caro; ler a spec custa pouco.

## Decisão
O humano aprova a spec de cada mudança antes da construção (`kit aprovar NNN`). Depois disso, construção, portões, verificação e integração seguem sem ele, salvo no limite de tentativas.

## Consequências
O laço para a cada mudança esperando o humano uma vez. Requisitos de desempenho e de produto precisam estar na spec para o verificador cobrar.
