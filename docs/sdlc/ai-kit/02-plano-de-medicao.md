# Plano de medição com meta e prazo · ai-kit

> Aprovado pelo Leo em 2026-12-16 (gate da fase 2). Metas propostas pelo Claude a pedido dele.
> Revisado com C28 e C29 (passo 6 da Fase 0): M5 e a convenção do Gemini; **aprovado pelo Leo em 2026-12-17**.
> Linha de base escolhida pelo Leo: `rpf-project` e `oroboros-student-hub` ([hipótese](01-hipotese-priorizada.md#hipótese)).

## O que se compara

O primeiro projeto feito com o ai-kit (a Fase 2 do Harkness) contra os dois projetos feitos sem ele. A unidade é a **mudança entregue**: um PR mesclado na branch de integração.

## Métricas

Fontes da linha de base: o [relatório de otimização de tokens do rpf](anexos/rpf-relatorio-otimizacao-tokens.md) (do Leo, medido por transcrição das sessões 1 a 7) e os vereditos de revisão do oroboros (`specs/*/revisoes/`). Os custos do rpf são a preço de lista da API; o Leo usa assinatura, então o número é uma medida de comparação, não o que ele pagou.

A mudança do M2 roda num projeto existente (o imagin3d, C48): é prova do laço. As métricas dela são gravadas, mas ficam fora da comparação com a linha de base e da avaliação do M6.

| Métrica | Como calcular | Linha de base | Meta | Período de avaliação | Fonte dos dados |
|---|---|---|---|---|---|
| M1. Custo em tokens por mudança entregue | custo a preço de lista de todas as sessões de IA do período, dividido pelos PRs mesclados | rpf: US$ 12,03 (sessão 1), 6,66 (sessão 3), 5,27 (sessão 5), **5,12 (sessão 6, 7 PRs)**, 4,40 (sessão 7, 4 PRs). Oroboros: **sem dado** | **≤ US$ 5,12 por PR** na média dos 30 PRs | primeiros 30 PRs mesclados | rpf: relatório anexo §12–§13. Projeto novo: tokens reportados por `claude -p` e pelo AGY em cada etapa, convertidos a preço de lista ([design técnico](03-decisao-tecnica.md)) |
| M2. Tendência do custo à medida que o projeto cresce | custo médio por PR em blocos de 10 PRs, do primeiro ao último | rpf: caiu de sessão a sessão, mas por mudanças de governança no meio, não pelo crescimento do projeto. Oroboros: sem dado | **custo médio do 3º bloco ≤ o do 1º** | primeiros 30 PRs (3 blocos de 10) | idem M1 |
| M3. Rodadas de verificação por mudança | rodadas do verificador até a aprovação, em média por PR | rpf: 1,57 (sessão 1), 2,5 a 4,0 (sessão 2), 1,0 (sessões 5 e 6), 2,0 (sessão 7). Oroboros: 1,18 (53 vereditos em 45 fases) | **sem meta: indicador de acompanhamento** (ver observações) | primeiros 30 PRs | rpf: relatório anexo §3, §13. Oroboros: `specs/*/revisoes/` |
| M5. Horas bloqueadas por cota (C29) | soma dos intervalos em que uma mudança ficou esperando a cota de um fornecedor, por bloco de 10 PRs, separada por fornecedor | rpf: bateu o limite de 5 horas duas vezes no mesmo dia (relatório anexo, resumo), sem as horas medidas. Oroboros: sem dado | **sem meta: indicador de acompanhamento**; reabre C24 (Gemini escreve a spec) se mostrar que a cota do Claude é o gargalo | primeiros 30 PRs | o estado de espera por cota que o `kit` registra, com horário de entrada e de saída |
| M4. Taxa de mudanças que causam falha | PRs mesclados que precisaram de correção ou reversão depois, divididos pelo total | **sem dado** nos dois projetos | **≤ 15%** (suposição, sem linha de base) | primeiros 30 PRs | a medição do ai-kit, que precisa ligar cada correção ou reversão ao PR de origem |

## Convenções de cálculo

- **Gemini em M1 (C29):** a entrada do Gemini conta a preço de lista sem desconto de cache. Depende de o spike S1 mostrar que o AGY reporta tokens; se não reportar, a etapa de verificação fica fora de M1 e isso é registrado como lacuna. Os tokens do Gemini são registrados mesmo quando não há preço de lista.
- **Teto por mudança (C28):** o mesmo custo a preço de lista que alimenta M1 é somado pelo `kit` durante a mudança, que para ao atingir o teto (R6). O teto protege a meta de M1 mudança a mudança; não é meta.
- **Ensaios com as CLIs reais (decisão do Leo em 2026-12-17):** todo marco a partir do marco M3 que altera ou entrega o `kit` exige um ensaio antes de fechar — um laço completo, de `kit new` até `waiting-human` ou merge, com `claude` e `agy` reais numa cópia descartável — e os números desses ensaios ficam fora da comparação. No marco M2, os testes com modelo falso passaram todos, e três ensaios com as CLIs reais encontraram 5 defeitos.

## Por que estes números

- **M1 ≤ US$ 5,12:** o rpf só chegou a esse valor na sexta sessão, depois de seis ondas de ajuste. Se o ai-kit embute essas lições, o projeto novo deve começar nesse patamar, e não em US$ 12. A sessão 7 (US$ 4,40) não serve de meta: tem só 4 PRs.
- **M2 sem alta:** é a hipótese em si. O custo não pode crescer com o projeto.
- **M3 sem meta:** aprovar de primeira nem sempre é bom. Na sessão 7 do rpf, todos os 3 tickets precisaram de 2 rodadas porque o verificador pegou falhas reais de CI (relatório anexo §13.5). Uma meta alta de aprovação incentivaria um verificador frouxo. M3 é acompanhado junto com M4: se M3 cai e M4 sobe, o verificador está deixando passar.
- **M4 ≤ 15%:** não há linha de base, então a meta é uma suposição a revisar depois do primeiro bloco.
- **30 PRs:** o rpf mesclou 44 PRs nas sessões 3 a 7, e o oroboros, 31 no total. 30 é o tamanho de um projeto pequeno dos dois e dá três blocos de 10 para M2.

## Pendências

- **Linha de base pendente?** Sim, em parte:
  - o oroboros não tem custo (sessões na nuvem sem medição), e isso não pode ser recuperado;
  - M4 não tem linha de base em nenhum dos dois.
- **Comparabilidade:** rpf (Go, cliente) e oroboros (TypeScript, pessoal) são diferentes entre si e do projeto que virá. A comparação aponta tendência, não prova causa.
- **Quando avaliar:** ao completar 30 PRs mesclados no projeto novo, e não por data, porque o ritmo dos projetos do Leo varia muito.
- **Observações:** a medição precisa existir desde o primeiro PR do projeto novo, e não ser montada depois.
