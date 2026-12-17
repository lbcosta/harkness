# 0005. Provar antes de adicionar

- **Status:** aceito (2026-12-16, Leo: C10, C11); o item do teto de linhas é substituído pela [ADR 0013](0013-sem-teto-de-linhas-para-o-kit.md)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C10, C11; engenharia reversa do ai-kit legado (`research/02-retrospectiva/ai-kit-legacy-engenharia-reversa.md`).

## Contexto
O ai-kit legado construiu a plataforma antes de usar a rota: 15,5 mil linhas de Python contra 624 de Go, 2 tickets de produto, 15 funcionalidades nunca usadas, orquestrador com todas as execuções puladas.

## Decisão
- Vale para o Harkness: nenhuma funcionalidade entra no kit antes de a anterior ter rodado numa mudança real.
- O primeiro marco é uma única mudança real passando pelo laço inteiro.
- "Must" no PRD continua a significar "sem isso não testa a hipótese", não "tudo no primeiro marco".
- Os roteiros de jornada (R22) são escritos quando o produto chega à jornada.
- O programa que conduz o laço tem teto de linhas checado no CI do Harkness (valor proposto no design técnico). Subir o teto exige ADR.
