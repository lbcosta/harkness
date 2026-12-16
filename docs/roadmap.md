# Roadmap do Harkness

> Passo 5 da Fase 0. Roadmap com marcos, sem datas (decisão do Leo). Cada marco só começa quando o anterior fechou com evidência ([ADR 0005](adr/0005-provar-antes-de-adicionar.md)). Os requisitos citados são do [PRD](sdlc/ai-kit/02-prd.md).

| Fase | Marco | Entrega | Requisitos | Critério de saída |
|---|---|---|---|---|
| 0 | **M0. Produto definido** | PRD revisado, design técnico, ADRs, este roadmap | — | Leo aprova o design técnico e mescla o PR 1 |
| 1 | **M1. Spikes** | S1 (AGY sem terminal) e S2 (campos de uso do `claude -p`) | — | Resultado registrado no design técnico; se S1 falhar, o Leo decide o caminho |
| 1 | **M2. Uma mudança real pelo laço** | `kit` mínimo: `nova`, `avancar`, `aprovar`; `rota.toml`; prompts de spec, escritor e verificador; portões locais; `metricas.json` | R1, R2, R3, R4, R5, R6, R7, R8, R19, R23 | Uma mudança de um produto real vai da intenção ao merge, com spec aprovada, verificação pelo Gemini e métricas gravadas |
| 1 | **M3. Template publicável** | `template/` com nomes não descobríveis, publicação no `ai-kit`, checagens do Harkness, skill de entrevista, `kit gerar-ci` | R13, R14, R16, R17, R18, R24, R25, R26, R28 | CA23: um repositório criado pelo "Use this template" roda a primeira mudança sem cópia manual |
| 1 | **M4. Governança completa do MVP** | Varredura agendada com confirmação, `kit relatorio`, documentos de governança, postmortem | R9, R10, R11, R12, R15, R20, R21, R27 | Todos os critérios de aceite Must passam; o PRD está atendido |
| 2 | **M5. Primeiro produto com o ai-kit** | Um produto novo do Leo, desenvolvido só pelo laço | R22 sob demanda | 30 PRs mesclados |
| 2 | **M6. Avaliação da hipótese** | Relatório de auditoria contra rpf e oroboros | R20 | Leo decide, pelo M1–M4, se a hipótese se sustenta, e o resultado volta à fase 1 do /sdlc se não |
| depois | **M7. Benchmark controlado** | Repetições sobre mudanças já fechadas, por par modelo-harness (D5 completo) | — | Só depois de M6 |
| depois | **M8. Abrir para outros** | Modelos abertos, outros harnesses, adoção em projeto existente, times; logo antes de publicar como open source | — | Decisão do Leo de abrir o projeto |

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
| Qual produto real recebe a mudança de M2 e depois vira o produto de M5 | Antes de começar M2 |
| Aprovação do design técnico (gate da fase 3 do /sdlc) | Fecha M0 |
