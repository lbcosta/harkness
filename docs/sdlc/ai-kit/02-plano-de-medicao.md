# Plano de medição com meta e prazo · ai-kit

> Rascunho de 2026-12-16. Metas e período aguardam o Leo.
> Linha de base escolhida pelo Leo: `rpf-project` e `oroboros-student-hub` ([hipótese](01-hipotese-priorizada.md#hipótese)).

## O que se compara

O primeiro projeto feito com o ai-kit (a Fase 2 do Harkness) contra os dois projetos feitos sem ele. A unidade é a **mudança entregue**: um PR mesclado na branch de integração.

## Métricas

| Métrica | Como calcular | Linha de base | Meta | Período de avaliação | Fonte dos dados |
|---|---|---|---|---|---|
| M1. Custo em tokens por mudança entregue | custo a preço de lista de todas as sessões de IA, dividido pelos PRs mesclados no período | rpf: US$ 5,12 por PR (sessão 6), US$ 6,77 por ticket (sessão 3), US$ 12,03 (sessão 1). Oroboros: **sem dado** | a definir | a definir | rpf: `docs/agents/communication.md` (medição por transcrição). Projeto novo: a medição que o ai-kit entregar |
| M2. Tendência do custo à medida que o projeto cresce | inclinação de M1 por bloco de N PRs (do primeiro ao último bloco) | rpf: caiu entre as sessões, mas por mudanças de governança no meio, não por crescimento do projeto. Oroboros: sem dado | não subir entre o primeiro e o último bloco (proposta) | a definir | idem M1 |
| M3. Aprovação na primeira verificação | mudanças aprovadas pelo verificador na primeira rodada, divididas pelo total de mudanças verificadas | rpf: 64,7% (sessão 3), 100% (sessões 5 e 6). Oroboros: 82% (37 de 45 fases) | a definir | a definir | rpf: `docs/agents/communication.md`. Oroboros: `specs/*/revisoes/` |
| M4. Taxa de mudanças que causam falha | mudanças mescladas que precisaram de correção ou reversão depois, divididas pelo total | **sem dado** nos dois projetos | a definir | a definir | a definir (exige registrar correção e reversão ligadas à mudança de origem) |

## Pendências

- **Linha de base pendente?** Sim, em parte:
  - M1 e M2 só têm linha de base do rpf. O oroboros rodou em sessões na nuvem sem medição de custo, e esse dado não pode ser recuperado.
  - M4 não tem linha de base em nenhum dos dois. Opção: medir só no projeto novo, contra uma meta absoluta, sem comparação.
- **Comparabilidade:** rpf (Go, cliente, 12 dias) e oroboros (TypeScript, pessoal, 6 dias ativos) são diferentes entre si e do projeto que virá. A comparação aponta tendência, não prova causa.
- **Quando avaliar:** a definir. Proposta: depois de um número fixo de mudanças entregues no projeto novo, e não por data, porque o ritmo dos projetos do Leo varia muito.
- **Observações:** o Leo quer método científico e uma "auditoria" contínua. A medição precisa existir desde a primeira mudança do projeto novo, não ser montada depois.
