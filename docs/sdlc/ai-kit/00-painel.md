# Painel · ai-kit (produto do Harkness)

**Tipo:** produto novo
**Fase atual:** 4. Implementação — M1 e M2 fechados; M3 a começar
**Progresso:** 1 ✅ → 2 ✅ → 3 ✅ → 4 ⬜ → 5 ⬜ → 6 ⬜ → 7 ⬜
**Próximo passo:** o Leo revisa o que foi feito na ausência dele no M2 (desvios e propostas em [versão em homologação](04-versao-em-homologacao.md)); depois, o plano do M3.

## Contexto deste dossiê
- Passo 3 da Fase 0 do Harkness. Por decisão do Leo, a descoberta e o PRD partem só do brainstorm dele, sem usar a pesquisa 01-landscape, a retrospectiva 02 nem as decisões D1–D8, para não ancorar.
- O cruzamento com esses artefatos é o passo 4 (reconciliação), depois do PRD.
- Neste passo, o ciclo vai até o PRD e o plano de medição (fases 1 e 2). As fases 3 a 7 entram na Fase 0 só como planejamento (passo 5).

## Decisões
| Data | Fase | Decisão | Quem decidiu |
|---|---|---|---|
| 2026-12-16 | — | Ciclo completo (produto novo); dossiê em `docs/sdlc/ai-kit/` do repositório `lbcosta/harkness` | Leo (plano da Fase 0) |
| 2026-12-16 | 1 | O ai-kit governa o ciclo de vida inteiro do produto | Leo |
| 2026-12-16 | 1 | Primeiro usuário: dev solo (o Leo); times ficam para depois | Leo |
| 2026-12-16 | 1 | Linha de base: rpf-project e oroboros-student-hub | Leo |
| 2026-12-16 | 1 | Gate da fase 1: avançar para o PRD | Leo |
| 2026-12-16 | 2 | Recorte do MVP: automatizar o laço de entrega; as outras jornadas vêm como roteiro | Leo |
| 2026-12-16 | 2 | Metas do plano de medição propostas pelo Claude, a pedido do Leo | Leo |
| 2026-12-16 | 2 | Gate da fase 2: PRD e plano de medição aprovados | Leo |
| 2026-12-16 | 3 | Gate da fase 3: programa `kit` conduz o laço (alternativa B do design técnico) | Leo |
| 2026-12-16 | 2 | PRD revisado com as decisões da [reconciliação](../../fase-0/04-reconciliacao.md) (C1–C18) | Leo |
| 2026-12-17 | 2 | Gate da fase 2 (retorno): PRD com R29–R33 e plano de medição com M5 aprovados (C19–C39) | Leo |
| 2026-12-17 | 3 | Sem teto de linhas para o `kit` (o de 800 linhas foi proposta do Claude, sem medição); o único teto de linhas é o da instrução fixa (R26). Pede ADR nova, porque a ADR 0005 cita o teto | Leo |
| 2026-12-17 | 2 | Valores iniciais: teto de US$ 15 por mudança; 24 h de espera pela conferência do Gemini; issue de aviso em inglês | Leo |
| 2026-12-17 | 3 | Adendo C40–C47 aceito: 2 reprovações por mudança, seams na spec, só achados com código reprovam, saída enxuta dos portões, reverificação incremental, modelo e esforço fixados, teto de cota de 85% quando houver medição; turnos mantidos | Leo |
| 2026-12-17 | 3 | Gate da fase 3 (retorno): design técnico com C19–C47 e taxonomia aprovados | Leo |
| 2026-12-17 | 3 | ADRs 0009–0014 e roadmap revisado aceitos; merge do PR 3 | Leo |
| 2026-12-17 | 4 | Verificador sem limite de turnos, só com o de 30 minutos: o AGY não oferece limite de turnos (spike S1) | Leo |
| 2026-12-17 | 4 | Merge do PR 4 com o resultado dos spikes: M1 fechado | Leo |
| 2026-12-17 | 4 | Plano do M2 em 7 fatias aprovado (merge do PR 7) | Leo |
| 2026-12-17 | 3 | C49: o teto de cota de 85% vale só para a janela de 5 horas, revisando o C47 | Leo |
| 2026-12-17 | 4 | Portão de segredos com gitleaks; `max_attempts = 2` na spec, no escritor (por rodada) e no verificador (por rodada), propostos pelo Claude | Leo ("resolva tudo") |

## Pendências e riscos aceitos
- Linha de base (rpf e oroboros) com lacunas: só o rpf mediu custo; nenhum mede falha em produção nem horas bloqueadas por cota.
- Spikes S1 e S2 passaram ([resultado](anexos/spikes-m1.md)). Ambiente do M2 conferido: `bwrap`, `socat` e AGY oficial no WSL; o sandbox do próprio Claude Code foi exercitado no ensaio da fatia 6 (bloqueou a rede; a escrita fora da pasta foi barrada antes, pela permissão).

## Retornos
| Data | De → para | Motivo |
|---|---|---|
| 2026-12-16 | 4 → 2 e 3 | Aplicar as decisões C19–C39 da [reconciliação](../../fase-0/04-reconciliacao.md) (comparativo com o workflow do ai-kit-legacy) ao PRD, ao plano de medição e ao design técnico |
| 2026-12-17 | 4 | Produto do M2: `lbcosta/imagin3d`, projeto existente usado só como banco de prova do laço; primeira mudança: a câmera (itens 2.1 e 2.2 do checklist dele). C48 corrige roadmap, PRD e plano de medição | Leo |
