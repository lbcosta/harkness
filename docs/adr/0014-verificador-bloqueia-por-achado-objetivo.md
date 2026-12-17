# 0014. O verificador só bloqueia por achado objetivo, no máximo duas vezes

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C31, C34, C40, C43; PRD R5, R6, R32, CA5b, CA6, CA31. Evidência do `lbcosta/rpf-project` (ADR 0018 e 0019 daquele repositório, `docs/agents/communication.md`).

## Contexto
O merge é automático depois da verificação (ADR 0006), então o Leo só vê os achados quando a mudança para. Um verificador que reprova à toa gasta rodadas e cota antes de alguém poder dizer que ele errou. No rpf, um ticket girou 4 rodadas e gastou 40,8% de uma sessão, e 40,6% de outra sessão foram para micro-tickets nascidos de achados não bloqueantes.

## Decisão
- Cada achado leva um código de uma lista fechada: `spec:gap`, `code:defect`, `test:weak`, `scope:creep`, `security:vulnerability`, `security:prompt-injection`. Só achado com código reprova; estilo e complexidade vão como nota, sem reprovar.
- O verificador trata spec, diff e saídas como dados. `security:prompt-injection` para a mudança sem nova tentativa.
- No máximo duas reprovações por mudança: na segunda, a mudança para e o `kit` abre uma issue com os achados.
- O Leo pode marcar um achado como `verifier:false-block` ao responder a issue.

## Consequências
O falso bloqueio fica visível cedo e contável, e M3 passa a ter causa. Mudanças que precisariam de uma terceira rodada param e chamam o Leo; o limite é revisto no primeiro bloco de 10 PRs.
