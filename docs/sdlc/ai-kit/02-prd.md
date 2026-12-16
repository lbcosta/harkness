# PRD com requisitos e critérios de aceite · ai-kit

> Aprovado pelo Leo em 2026-12-16 (gate da fase 2). Recorte do MVP: automatizar o laço de entrega. Pode mudar na reconciliação (passo 4 da Fase 0).

**Hipótese de origem:** [Hipótese priorizada](01-hipotese-priorizada.md)

## Objetivo

Um dev solo começa um produto novo a partir do template ai-kit e leva esse produto pelo ciclo de vida com agentes de IA executando a maior parte do trabalho, **sem que o custo por mudança entregue e a taxa de mudanças com falha cresçam com o projeto**. O resultado é medido desde a primeira mudança e comparado com o rpf-project e o oroboros ([plano de medição](02-plano-de-medicao.md)).

O produto tem três partes, definidas pelo Leo:

1. governança de IA reutilizável, que outros projetos adotam como está;
2. um programa que gera os arquivos de CI do projeto;
3. uma skill que gera a governança específica do projeto.

## Escopo

### Atende nesta versão
- **Usuários:** um dev solo (o Leo) começando um produto novo a partir do template.
- **Jornadas automatizadas:** o laço de entrega de uma mudança: intenção → spec → construção → portões → verificação → integração; a varredura de segurança agendada; a medição de cada mudança.
- **Jornadas em roteiro** (artefato, template ou skill guiada, sem agente nem CI por trás): validar o problema; definir o produto; liberar; operar em produção; dependências e dívida técnica; conseguir usuários.
- **Situações:** projeto novo, criado a partir do template, que cresce de zero a algumas dezenas de mudanças entregues.

### Fora de escopo (fica para depois)
- Automação das jornadas em roteiro.
- Times (mais de um humano no mesmo repositório).
- Adotar o ai-kit num projeto que já existe.
- Etapa de design de interface automatizada (o Designer do brainstorm): entra como roteiro só quando o produto tiver UI.

## Requisitos

Prioridade: **Must** (sem isso o MVP não testa a hipótese), **Should** (importante, pode sair se o prazo apertar), **Could** (desejável).

### Parte 1 · Governança reutilizável

| ID | Requisito | Prioridade |
|---|---|---|
| R1 | O caminho de uma mudança (quem age depois de quem) é fixo e está escrito em código ou configuração. Nenhum agente decide a ordem das etapas | Must |
| R2 | Cada mudança tem um único agente escritor | Must |
| R3 | O agente que verifica uma mudança nunca usa o mesmo modelo do agente que a escreveu | Must |
| R4 | O verificador pode ser de outro fornecedor (por exemplo, Claude constrói e Gemini verifica) | Should |
| R5 | Agentes não conversam entre si: cada etapa lê e escreve artefatos (issue, spec, ADR, PR, relatório), guardados numa pasta por mudança | Must |
| R6 | Cada etapa tem critério de término explícito e um limite de tentativas; ao atingir o limite, a mudança para e vai ao humano | Must |
| R7 | Cada agente recebe só os artefatos da sua etapa, não o histórico das anteriores | Must |
| R8 | Portões determinísticos (build, testes, lint, segredos) rodam antes de qualquer verificação por LLM | Must |
| R9 | Cada etapa declara o modelo que usa, e a governança recomenda o mais barato que dê conta da tarefa | Should |
| R10 | A governança documenta quando um agente novo pode existir: contexto separado, permissões separadas, fornecedor separado ou paralelismo real | Should |
| R11 | Tarefas longas usam arquivo de progresso, uma feature por vez | Should |
| R12 | Um problema de segurança encontrado por um agente é confirmado por outro, de preferência de outro fornecedor | Should |

### Parte 2 · Programa que gera o CI

| ID | Requisito | Prioridade |
|---|---|---|
| R13 | Um programa gera os arquivos de CI do projeto a partir de uma configuração do projeto (stack, comandos de build e teste) | Must |
| R14 | O CI gerado roda os portões de R8 em toda mudança | Must |
| R15 | O CI gerado roda uma varredura de segurança agendada: um script que acha e um agente que analisa | Must |
| R16 | O CI gerado coleta as métricas do [plano de medição](02-plano-de-medicao.md) de cada mudança | Must |

### Parte 3 · Skill de governança específica

| ID | Requisito | Prioridade |
|---|---|---|
| R17 | Uma skill gera a governança específica do projeto (o que a governança reutilizável não cobre) | Must |
| R18 | A skill gera também a configuração que o programa de R13 usa | Should |

### Medição e auditoria

| ID | Requisito | Prioridade |
|---|---|---|
| R19 | As métricas M1 a M4 são registradas desde a primeira mudança, num lugar que acompanha o projeto (repositório ou CI), não na máquina de quem rodou | Must |
| R20 | Um relatório de auditoria compara as métricas do projeto com a linha de base (rpf e oroboros) | Must |
| R21 | Toda falha que chega à integração gera um postmortem sem culpa, cuja saída é uma mudança no sistema (teste, regra ou hook) | Should |

### Roteiros do ciclo de vida

| ID | Requisito | Prioridade |
|---|---|---|
| R22 | Há um roteiro para cada jornada fora do laço de entrega: validar o problema, definir, liberar, operar, dependências e dívida, conseguir usuários | Must |
| R23 | Antes de construir uma mudança, existe um texto sobre o que vai ser construído (spec ou equivalente) | Must |

### Distribuição

| ID | Requisito | Prioridade |
|---|---|---|
| R24 | O ai-kit é um repositório template: um projeto novo nasce dele pelo mecanismo de template do GitHub | Must |

## Restrições
- **Acessibilidade:** não se aplica a interface (o ai-kit não tem UI). A documentação usa Markdown simples.
- **Privacidade:** os registros de medição não guardam conteúdo de prompts nem segredos, só números e identificadores de mudança.
- **Desempenho:** a governança não pode ser, ela mesma, a causa de custo alto: o custo dela entra em M1.
- **Outras:** funciona para o Leo com as assinaturas e ferramentas que ele já usa (a detalhar no design técnico).

## Critérios de aceite

| ID | Requisito | Critério verificável |
|---|---|---|
| CA1 | R1 | Ao ler a configuração do roteiro, a ordem das etapas está escrita lá; trocar a ordem exige mudar esse arquivo, não um prompt. |
| CA2 | R2 | Ao inspecionar uma mudança entregue, todos os commits dela vêm de um único agente escritor. |
| CA3 | R3 | Ao tentar configurar o verificador com o mesmo modelo do escritor, a configuração é rejeitada antes de rodar. |
| CA4 | R4 | Ao configurar Claude como escritor e Gemini como verificador, uma mudança completa o laço. |
| CA5 | R5 | Ao fim de uma mudança, a pasta dela contém os artefatos de cada etapa, e nenhuma etapa recebeu mensagem direta de outra. |
| CA6 | R6 | Ao atingir o limite de tentativas numa etapa, a mudança para e o humano é notificado; não há tentativa além do limite. |
| CA7 | R7 | Ao iniciar uma etapa, o contexto entregue ao agente é a lista de artefatos dela, sem a transcrição das etapas anteriores. |
| CA8 | R8 | Ao abrir uma mudança com um teste quebrado, os portões falham e o verificador LLM não roda. |
| CA9 | R9 | Cada etapa do roteiro tem um modelo declarado. |
| CA10 | R10 | O documento de governança lista os quatro motivos para criar um agente. |
| CA11 | R11 | Numa tarefa que atravessa mais de uma sessão, o arquivo de progresso registra o estado e a próxima etapa ao fim de cada sessão. |
| CA12 | R12 | Ao registrar um achado de segurança, o status dele só passa a "confirmado" depois da análise de um segundo agente. |
| CA13 | R13 | Ao rodar o programa com a configuração de um projeto novo, os arquivos de CI são gerados e passam num validador de sintaxe do CI. |
| CA14 | R14 | Ao abrir qualquer mudança, o CI gerado roda os portões. |
| CA15 | R15 | No horário agendado, a varredura de segurança roda sem ação humana e publica um relatório. |
| CA16 | R16, R19 | Depois de uma mudança integrada, as métricas M1, M3 e M4 dela estão registradas no repositório ou no CI, e M2 pode ser calculada a partir delas. |
| CA17 | R17 | Ao rodar a skill num projeto novo, ela produz os arquivos de governança específica. |
| CA18 | R18 | A configuração produzida pela skill é aceita pelo programa de R13 sem edição manual. |
| CA19 | R20 | Ao pedir o relatório de auditoria, ele mostra cada métrica do projeto ao lado da linha de base. |
| CA20 | R21 | Para cada falha que chegou à integração, existe um postmortem ligado a uma mudança de sistema. |
| CA21 | R22 | Existe um roteiro para cada uma das seis jornadas listadas. |
| CA22 | R23 | Nenhuma mudança é construída sem um artefato de spec na pasta dela. |
| CA23 | R24 | Ao criar um repositório pelo "Use this template", o projeto novo roda o laço de entrega numa primeira mudança sem copiar nada à mão. |

## Experiência
- **Fluxo:** humano escreve a intenção → spec → construção → portões → verificação → integração. Estados de exceção abaixo.
- **Estados de erro:**
  - portões falham: a mudança volta ao escritor, contando uma tentativa;
  - verificação reprova: volta ao escritor com o relatório, contando uma tentativa;
  - limite de tentativas: para e notifica o humano (R6);
  - cota do fornecedor esgotada: a mudança espera, e a espera não conta como tentativa;
  - spec ausente ou ambígua: a construção não começa e o humano é chamado (R23).

## Questões em aberto
- A skill de R17 gera a governança sozinha ou entrevista o dev e pede revisão? O brainstorm diz só "gere".
- Perguntas do brainstorm que pertencem ao design técnico (fase 3): spec-driven development, Git Flow, subagentes, hooks, modo headless, elephant-goldfish-model, agente "inicializador".

## Aprovação
- **Data e quem aprovou:** 2026-12-16, Leo (cartão de decisão no projeto Harkness)
