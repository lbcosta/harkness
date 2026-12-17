# Roadmap do Harkness

> Passo 5 da Fase 0; revisado em 2026-12-17 com C19–C47 ([reconciliação](fase-0/04-reconciliacao.md)); **aprovado pelo Leo em 2026-12-17**. Roadmap com marcos, sem datas (decisão do Leo). Cada marco só começa quando o anterior fechou com evidência ([ADR 0005](adr/0005-provar-antes-de-adicionar.md)). Os requisitos citados são do [PRD](sdlc/ai-kit/02-prd.md).

| Fase | Marco | Entrega | Requisitos | Critério de saída |
|---|---|---|---|---|
| 0 | **M0. Produto definido** | PRD revisado, design técnico, ADRs, este roadmap; revisão com C19–C47 | — | Fechado com o merge do PR 1 (2026-12-16); a revisão fecha com o merge do PR 3 |
| 1 | **M1. Spikes** | S1 (AGY sem terminal, só leitura, limite de turnos, uso de cota) e S2 (campos de uso do `claude -p`, negações, porcentagem de cota), com o roteiro das armadilhas do modo headless (C26) | — | Resultado registrado no design técnico; se S1 falhar, o Leo decide o caminho; diz se o teto de cota antecipado (C47) tem medição |
| 1 | **M2. Uma mudança real pelo laço** | `kit` mínimo, construído no Harkness e instalado à mão num projeto existente pequeno, o `lbcosta/imagin3d`, porque o `template/` só chega no M3 (C48): `new`, `advance`, `approve`; `route.toml` com limites de turnos, tempo e 2 reprovações; teto de US$ 15; prompts de spec (com code seams), escritor e verificador (taxonomia, injeção, reverificação incremental); portões locais com saída enxuta; isolamento e push e merge pelo `kit`; parada por caminho; espera pelo Gemini; issue de aviso; teto de cota se houver medição; `metrics.json` com M5; testes negativos de CA3, CA6, CA8 e CA22 (C19–C21, C27–C29, C31–C34, C40, C41, C43–C47) | R1–R8, R19, R23, R29, R30, R31, R32 | Uma mudança de um produto real vai da intenção ao merge, com spec aprovada, verificação pelo Gemini e métricas gravadas; os testes negativos passam; o tamanho do `kit` é registrado. Cumprido em 2026-12-17 ([evidência](sdlc/ai-kit/04-versao-em-homologacao.md)) |
| 1 | **M3. Template publicável** | `template/` com nomes não descobríveis e em inglês, publicação no `ai-kit`, checagens do Harkness, skill de entrevista, `kit generate-ci`, `governance/new-repository.md` com o que o template não copia (C37, C38), tiers de modelo por papel (ADR 0015) | R13, R14, R16, R17, R18, R24, R25, R26, R28, R33, R34 | CA23: um repositório criado pelo "Use this template" roda a primeira mudança sem cópia manual; ensaio com as CLIs reais |
| 1 | **M4. Governança completa do MVP** | Varredura agendada com confirmação, `kit report`, documentos de governança, postmortem com a escada (C30), gatilhos dos recursos desligados (C36), portão de tamanho do diff (C39) | R9, R10, R11, R12, R15, R20, R21, R25, R27 | Todos os critérios de aceite Must passam; o PRD está atendido; ensaio com as CLIs reais |
| 2 | **M5. Primeiro produto com o ai-kit** | Um produto novo do Leo, desenvolvido só pelo laço | R22 sob demanda | 30 PRs mesclados |
| 2 | **M6. Avaliação da hipótese** | Relatório de auditoria contra rpf e oroboros | R20 | Leo decide, pelas métricas M1–M5, se a hipótese se sustenta, e o resultado volta à fase 1 do /sdlc se não |
| depois | **M7. Benchmark controlado** | Repetições sobre mudanças já fechadas, por par modelo-harness (D5 completo) | — | Só depois de M6 |
| depois | **M8. Abrir para outros** | Modelos abertos, outros harnesses, adoção em projeto existente, times; logo antes de publicar como open source | — | Decisão do Leo de abrir o projeto; ensaio com as CLIs reais |

> **Ensaio com as CLIs reais (decisão do Leo em 2026-12-17):** todo marco a partir do M3 que altera ou entrega o `kit` só fecha depois de um ensaio com `claude` e `agy` reais (definido no [plano de medição](sdlc/ai-kit/02-plano-de-medicao.md#convenções-de-cálculo)). No M2, os testes com modelo falso passaram todos, e três ensaios com as CLIs reais encontraram 5 defeitos.

## Questões em aberto de `decisoes.md`

| # | Questão | Situação |
|---|---|---|
| 1 | Contra o que o CI mede | Respondida: mudanças reais do projeto ([ADR 0003](adr/0003-medir-mudancas-reais-no-repositorio.md)); benchmark em M7 |
| 2 | Orçamento da medição | Respondida: zero chamada extra no MVP ([ADR 0003](adr/0003-medir-mudancas-reais-no-repositorio.md)) |
| 3 | Harnesses suportados | Respondida: Claude Code, com Gemini pelo AGY ([ADR 0004](adr/0004-claude-code-e-gemini-por-assinatura.md)); outros em M8 |
| 4 | Lista de nomes descobríveis | Respondida: [ADR 0001](adr/0001-separar-governanca-de-dev-e-de-produto.md); cresce em M8 |

## Pendente com o Leo

| Questão | Prazo |
|---|---|
| Qual produto novo recebe o M5 (o imagin3d é só o banco de prova do M2, C48) | Antes de começar M5 |
