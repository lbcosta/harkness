# 0010. Mudança verificada só pelo reserva espera a conferência do Gemini

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C20 (IDE-02); PRD R3, CA3b. Altera a exceção de cota da [ADR 0002](0002-verificador-obrigatorio-de-outro-fornecedor.md).

## Contexto
A ADR 0002 deixa outro modelo do mesmo fornecedor verificar quando a cota do Gemini acaba, para não desperdiçar a assinatura. Modelos do mesmo fornecedor tendem a errar do mesmo jeito; com a exceção, uma mudança pode integrar sem nenhum olhar de outro fornecedor.

## Decisão
- O reserva continua verificando, e a mudança avança até o merge.
- O merge espera a verificação do Gemini quando a cota voltar (estado `waiting-verifier`). Aprovada, integra.
- Se a espera passar de `[verify] fallback_merge_wait_hours` (valor inicial: 24 h, decidido pelo Leo em 2026-12-17), o `kit` abre uma issue e o Leo decide.

## Consequências
Nenhuma mudança integra só com verificação do mesmo fornecedor sem o Leo saber. Com a cota do Gemini curta, essas mudanças formam fila; as horas de espera entram em M5. O registro de modelo e fornecedor da ADR 0002 continua.
