# Hipótese priorizada · ai-kit

> Escrito em 2026-12-16, a partir do brainstorm do Leo e das respostas dele no mesmo dia (projeto Harkness).

## Problema

- **O que a pessoa tenta fazer:** levar um produto de software por todo o ciclo de vida (validar o problema, construir, garantir segurança e qualidade, operar em produção, conseguir usuários) usando agentes de IA para a maior parte da execução.
- **Dificuldade:** à medida que o projeto cresce, a pessoa perde o controle do que a IA faz. As tentativas de recuperar o controle têm custo próprio: a IA lê o que não precisa, erra as tarefas e refaz trabalho.
- **Consequência:** a IA aumenta a vazão e, junto, a instabilidade da entrega. "Sem portões fortes, você só quebra mais rápido. (É o que tem acontecido)." O custo em tokens sobe, e o resultado não é confiável o bastante para deixar a IA seguir sozinha.

Duas forças puxam em sentidos opostos e fazem parte do mesmo problema:

1. **Pouco controle:** a IA repete passos, desobedece à spec, não sabe quando parar, e os erros chegam à entrega.
2. **Controle caro:** regras, revisões e contexto extra custam tokens e tempo, e às vezes atrapalham a própria tarefa.

## Quem é afetado

| Grupo | Situação em que o problema ocorre |
|---|---|
| O Leo, como dev solo que delega a maior parte da execução à IA | Projeto passa da fase inicial e começa a ter muitas features, ADRs e PRs; tarefas longas que atravessam várias sessões |
| Quem começa um projeto novo com IA (o Leo, primeiro) | Precisa montar a governança do zero a cada projeto |
| Times que usam agentes de IA | **Fora do primeiro público** (decisão do Leo, 2026-12-16): o primeiro usuário é um dev solo. Times ficam como público futuro |

## Evidências

| Item | Evidência ou suposição | Fonte | Frequência / impacto |
|---|---|---|---|
| Manter o projeto crescendo sem perder o controle da IA é o que mais dá errado | Evidência (relato) | Leo, 2026-12-16 | não medido |
| Forçar o controle custa caro: leitura desnecessária, erros nas tarefas, retrabalho | Evidência (relato) | Leo, 2026-12-16 | não medido; a linha de base da fase 2 traz os números do rpf |
| "Sem portões fortes, você só quebra mais rápido. (É o que tem acontecido)" | Evidência (relato) | Leo, 2026-12-16 | não medido |
| A IA amplifica a vazão e a instabilidade da entrega | Fonte externa citada pelo Leo (DORA), não conferida neste dossiê | brainstorm | — |
| Os modos de falha de sistemas multiagente se dividem em design do sistema, desalinhamento entre agentes e verificação de tarefa; os mais comuns são repetir passos, desobedecer à spec e não saber parar | Fonte externa citada pelo Leo (MAST), não conferida neste dossiê | brainstorm | — |
| Times teriam o mesmo problema | Suposição, fora do primeiro público | Leo, 2026-12-16 | — |
| Cada projeto novo reconstrói a governança do zero | Suposição (implícita no pedido de um template reutilizável) | brainstorm | não medido |

## Hipótese

Se um projeto começar de um template com (1) uma governança de IA reutilizável, (2) um programa que gera os arquivos de CI e (3) uma skill que gera a governança específica do projeto, então **o projeto cresce sem que o custo por mudança entregue e a taxa de mudanças com falha cresçam junto**, para devs e times que delegam a execução a agentes de IA, porque cada agente recebe só o contexto e a permissão que precisa, segue um roteiro fixo com critério de término explícito, e tem seu trabalho conferido por portões determinísticos e por um verificador independente antes de chegar à entrega.

**Resultado observável que sustentaria a hipótese** (as metas viram números no plano de medição da fase 2):

- o custo em tokens por mudança entregue fica estável (ou cai) à medida que o projeto acumula mudanças, em vez de subir;
- a taxa de mudanças que causam falha e a taxa de retrabalho (mudanças devolvidas pela verificação) ficam abaixo de uma meta;
- tudo isso medido por uma auditoria contínua, para que o resultado seja verificável e não uma impressão.

**Linha de base** (decisão do Leo, 2026-12-16): os projetos `rpf-project` e `oroboros-student-hub`, feitos sem o ai-kit. Os números serão levantados no plano de medição da fase 2. Limites já conhecidos, a tratar lá:
- só o rpf mediu custo em tokens; o oroboros não tem dado de custo;
- nenhum dos dois mede taxa de mudanças que causam falha em produção;
- os dois projetos são de tipos diferentes (Go para um cliente; app pessoal em TypeScript), e a comparação com um terceiro projeto vai ter essa diferença.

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

## Escopo

**O ai-kit governa o ciclo de vida inteiro do produto** (decisão do Leo, 2026-12-16), não só o desenvolvimento: validar se existe um problema real; segurança, privacidade e qualidade do código; dependências e dívida técnica; infraestrutura; conseguir usuários; manter o produto em produção.

**Risco:** é um escopo muito maior que o de um kit de desenvolvimento. O PRD (fase 2) vai precisar separar o que entra no MVP do que fica para depois, ou o MVP incha.

## Decisão

- **Opção:** avançar para a fase 2.
- **Benefício esperado:** o Leo para de reconstruir a governança a cada projeto, e um projeto novo começa com portões e medição desde o primeiro commit.
- **Esforço aproximado:** alto. O escopo é o ciclo de vida inteiro e o produto tem três partes (governança reutilizável, gerador de CI, skill de governança específica).
- **Incertezas:**
  - o resultado observável ainda é uma proposta, e a linha de base (rpf e oroboros) tem lacunas conhecidas;
  - não se sabe se a mesma governança serve para produtos muito diferentes;
  - o escopo amplo pode atrasar o primeiro uso real.
- **Outras prioridades consideradas:** a Fase 2 do Harkness (construir um produto com o ai-kit) depende deste item. Adiar o ai-kit adia a Fase 2.
- **Justificativa:** o problema tem relato direto e repetido do usuário, que também é o primeiro usuário. A hipótese tem um resultado observável e uma linha de base escolhida. O que falta (metas, recorte do MVP) é trabalho da fase 2, não da descoberta.
- **Data e quem decidiu:** 2026-12-16, Leo (cartão de decisão no projeto Harkness)
