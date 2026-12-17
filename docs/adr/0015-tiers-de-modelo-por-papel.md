# 0015. Tier por papel, não modelo; tabela de tiers por provedor

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** pedido do Leo na thread "Tornar o AI Kit independente de provedor" (2026-12-17); PRD R3, R34, CA3, CA34. Complementa as ADRs [0002](0002-verificador-obrigatorio-de-outro-fornecedor.md) e [0010](0010-verificacao-do-reserva-espera-o-gemini.md); não muda a [0004](0004-claude-code-e-gemini-por-assinatura.md).

## Contexto
O `route.toml` nomeava o modelo de cada etapa (`claude-sonnet-5-5`, `gemini-4-neon`) e o agente que o roda. Trocar de assinatura ou de geração de modelo exigia reescrever a rota, e a regra do verificador (outro fornecedor; reserva do mesmo fornecedor, nunca o mesmo modelo) estava escrita em termos de Claude e Gemini. O Leo quer que o ai-kit diga a força de modelo que cada papel precisa, e que cada projeto escolha os provedores no início.

## Decisão
- O `route.toml` declara **tier** e esforço por etapa de modelo, nunca o modelo. Tier 1 é o mais forte.
- `model-tiers.toml` é a tabela tier × provedor × modelo dos planos assinados. Critério do tier: a posição do modelo na linha do próprio fornecedor (topo, meio, leve), conferida com o Artificial Analysis Intelligence Index. Cada linha registra plano e data da conferência; a tabela é revista quando um fornecedor lança ou aposenta um modelo.
- `ai-kit.toml`, seção `[providers]`, lista por papel os provedores em ordem de preferência, escolhidos no início do projeto.
- Regra de resolução: o construtor usa o primeiro provedor da sua lista. O verificador usa o primeiro provedor da sua lista diferente do construtor, no tier do verificador. O seguinte da lista é o reserva, no mesmo tier; se isso der o modelo do construtor, sobe um tier (do tier 1, desce um). A ADR 0010 continua: mudança verificada só pelo provedor do construtor espera o outro antes do merge.
- Um provedor pode estar na tabela sem que o `kit` saiba rodá-lo num papel. Escolhê-lo nesse papel é recusado até existir adaptador, provado por spike como o S1 do AGY. Hoje: Claude Code faz spec, escrita e reserva; AGY (Gemini) verifica. OpenAI (Codex, plano ChatGPT Plus) entra na tabela só como referência.
- Fable 5.2 fica fora da tabela: no Claude Pro ele só roda com créditos pagos, fora da cota.

## Consequências
Trocar de geração de modelo é editar uma linha da tabela, e a rota fica igual entre projetos com assinaturas diferentes. Os valores decididos em 2026-12-17 (spec Opus, escritor Sonnet, verificador Neon, reserva Opus, todos `medium`) viram spec tier 1, escritor tier 2, verificador tier 2, e a regra do reserva dá o Opus. `model-tiers.toml` entra nos caminhos que param antes do merge (R29). Gemini ou OpenAI escrevendo exige isolamento equivalente ao do Claude Code (R30) e fica para um marco próprio, com spike; até lá, a independência de provedor vale para a tabela e para a rota, não para o laço inteiro.
