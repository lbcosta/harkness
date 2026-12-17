# 0002. Verificador obrigatório, de outro fornecedor

- **Status:** aceito (2026-12-16, Leo: C4 e a exceção de cota); a exceção de cota é complementada pela [ADR 0010](0010-verificacao-do-reserva-espera-o-gemini.md)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C4; PRD R3, R4, R25.

## Contexto
D3 deixa revisores automáticos desligados por padrão até haver medição. A hipótese do ai-kit, porém, depende de alguém pegar erro sem o humano ler o código. O Leo quer a dinâmica de um dev mais um revisor de PR.

## Decisão
- Toda mudança é verificada depois do escritor por um agente de fora. A verificação não pode ser desligada. É a única exceção a D3.
- O verificador é de outro fornecedor: com Claude escrevendo, Gemini verifica.
- Exceção de cota: com a cota do Gemini esgotada, outro modelo do mesmo fornecedor do escritor pode verificar (por exemplo, Sonnet verificando Opus). Nunca o mesmo modelo. Motivo do Leo: não desperdiçar a assinatura parada.
- Cada mudança registra modelo e fornecedor do escritor e do verificador.
- Subagentes, papéis extras (tester, documenter), hooks no agente e revisões LLM extras seguem desligados por padrão.

## Consequências
Sem critério de reversão: M3 e M4 ajustam como o verificador trabalha, não se ele existe. A auditoria compara M4 entre verificação por outro fornecedor e pelo mesmo, o que dá uma primeira medida do viés de autopreferência no uso real.
