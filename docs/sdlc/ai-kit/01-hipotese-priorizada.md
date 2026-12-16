# Hipótese priorizada · ai-kit

> Rascunho de 2026-12-16, a partir do brainstorm do Leo (mensagem de 2026-12-16 no projeto Harkness). Marcas "a confirmar" dependem de resposta dele.

## Problema

- **O que a pessoa tenta fazer:** fazer um projeto de software crescer usando agentes de IA para a maior parte da execução (escrever, testar, revisar), e manter esse projeto em produção.
- **Dificuldade:** à medida que o projeto cresce, a pessoa perde o controle do que a IA faz. As tentativas de recuperar o controle têm custo próprio: a IA lê o que não precisa, erra as tarefas e refaz trabalho.
- **Consequência:** a IA aumenta a vazão e, junto, a instabilidade da entrega. "Sem portões fortes, você só quebra mais rápido. (É o que tem acontecido)." O custo em tokens sobe, e o resultado não é confiável o bastante para deixar a IA seguir sozinha.

Duas forças puxam em sentidos opostos e fazem parte do mesmo problema:

1. **Pouco controle:** a IA repete passos, desobedece à spec, não sabe quando parar, e os erros chegam à entrega.
2. **Controle caro:** regras, revisões e contexto extra custam tokens e tempo, e às vezes atrapalham a própria tarefa.

## Quem é afetado

| Grupo | Situação em que o problema ocorre |
|---|---|
| O Leo, como dev solo que delega a maior parte da execução à IA | Projeto passa da fase inicial e começa a ter muitas features, ADRs e PRs; tarefas longas que atravessam várias sessões |
| Times que usam agentes de IA (a confirmar: tamanho, maturidade, quem configura) | Mesmo cenário, com mais de um humano e mais de um agente mexendo no mesmo repositório |
| Quem começa um projeto novo com IA | Precisa montar a governança do zero a cada projeto |

## Evidências

| Item | Evidência ou suposição | Fonte | Frequência / impacto |
|---|---|---|---|
| Manter o projeto crescendo sem perder o controle da IA é o que mais dá errado | Evidência (relato) | Leo, 2026-12-16 | a definir |
| Forçar o controle custa caro: leitura desnecessária, erros nas tarefas, retrabalho | Evidência (relato) | Leo, 2026-12-16 | a definir (não há número de custo neste dossiê) |
| "Sem portões fortes, você só quebra mais rápido. (É o que tem acontecido)" | Evidência (relato) | Leo, 2026-12-16 | a definir |
| A IA amplifica a vazão e a instabilidade da entrega | Fonte externa citada pelo Leo (DORA), não conferida neste dossiê | brainstorm | — |
| Os modos de falha de sistemas multiagente se dividem em design do sistema, desalinhamento entre agentes e verificação de tarefa; os mais comuns são repetir passos, desobedecer à spec e não saber parar | Fonte externa citada pelo Leo (MAST), não conferida neste dossiê | brainstorm | — |
| Times teriam o mesmo problema | Suposição | Leo, 2026-12-16 ("pode servir para times") | a definir |
| Cada projeto novo reconstrói a governança do zero | Suposição (implícita no pedido de um template reutilizável) | brainstorm | a confirmar |

## Hipótese

Se um projeto começar de um template com (1) uma governança de IA reutilizável, (2) um programa que gera os arquivos de CI e (3) uma skill que gera a governança específica do projeto, então **o projeto cresce sem que o custo por mudança entregue e a taxa de mudanças com falha cresçam junto**, para devs e times que delegam a execução a agentes de IA, porque cada agente recebe só o contexto e a permissão que precisa, segue um roteiro fixo com critério de término explícito, e tem seu trabalho conferido por portões determinísticos e por um verificador independente antes de chegar à entrega.

**Resultado observável que sustentaria a hipótese** (proposta, a confirmar):

- o custo em tokens por mudança entregue fica estável (ou cai) à medida que o projeto acumula mudanças, em vez de subir;
- a taxa de mudanças que causam falha e a taxa de retrabalho (mudanças devolvidas pela verificação) ficam abaixo de uma meta;
- tudo isso medido por uma auditoria contínua, para que o resultado seja verificável e não uma impressão.

Linha de base: **a definir**. Sem ela, não há como dizer depois se o ai-kit melhorou alguma coisa.

## Ideias de solução do brainstorm (guardadas para as fases 2 e 3)

Registradas aqui para não se perderem. Não fazem parte do problema e serão avaliadas na definição do produto e no design técnico.

**Estrutura do time**
- O "time" é um workflow: roteiro fixo, em código ou configuração; agência só dentro de cada passo.
- Papéis: orquestração determinística e programática; Builder (faz a tarefa); Verifier (confere, nunca do mesmo modelo); Security (cron com script + agente); Designer (só quando há UI).
- Um agente novo só nasce por contexto separado, permissões separadas, fornecedor separado ou paralelismo real. Senão, vira passo, skill ou prompt.
- Criar um agente só quando o primeiro não der conta.
- Um escritor por mudança; não dividir um PR entre vários agentes escritores. Paralelizar pesquisa e auditoria, não desenvolvimento.
- Quem acha um problema não confirma que ele é real; outro agente confirma, de preferência de outro fornecedor.
- Trocar de fornecedor (Claude × Gemini) para evitar viés de resposta própria.
- Definição dos agentes para instanciá-los "como funções".

**Comunicação e contexto**
- Artefatos em vez de chat: issue (intenção), spec (aceite), ADR (decisão), PR (mudança), relatório (achados). Agentes nunca conversam diretamente.
- Preferir contrato por artefato (X-as-a-Service); evitar colaboração por chat.
- Uma pasta de artefatos por mudança.
- Passar a cada agente só o resumo necessário, não o histórico.
- Carga cognitiva ≈ janela de contexto: escopo de cada agente cabe com folga.
- Agentes sem memória persistente. Tarefas longas: arquivo de progresso, lista de features, uma feature por vez, commits frequentes, agente "inicializador".

**Custo**
- Modelo mais barato que dê conta (ex.: Haiku como explorador).
- O modelo forte "mastiga" a tarefa até ela caber num modelo menor.

**Qualidade, segurança e aprendizado**
- Critério de término explícito e spec verificável para cada agente.
- Portões fortes.
- Postmortem sem culpa: a saída é mudança de sistema (teste, regra no `AGENTS.md`, hook).
- KPIs DORA para um agente de qualidade.
- Escrever sobre o que vai construir antes de construir.
- Método científico e "audit" para saber se funcionou.

**Perguntas abertas do brainstorm**
- Spec-driven development entra em algum lugar?
- Subagentes, skills, hooks, security-review e modo headless: quais usar?
- O plugin "elephant-goldfish-model" serve?
- Git Flow faz sentido num fluxo de IA?

**Forma do produto (já definida pelo Leo)**
- Repositório template com: (1) governança reutilizável; (2) programa que gera o CI; (3) skill que gera a governança específica do projeto.

## Escopo a confirmar

O brainstorm lista preocupações que vão além do desenvolvimento: validar se existe um problema real, gerenciar dependências e dívida técnica, sustentar a infraestrutura, conseguir usuários, manter o produto em produção. A confirmar se o ai-kit governa o ciclo de vida inteiro do produto ou só o desenvolvimento com IA.

## Decisão

- **Opção:** a definir (gate da fase 1)
- **Benefício esperado:** a definir
- **Esforço aproximado:** a definir
- **Incertezas:** a definir
- **Outras prioridades consideradas:** a definir
- **Justificativa:** a definir
- **Data e quem decidiu:** a definir
