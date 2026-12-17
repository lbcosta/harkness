# PRD com requisitos e critérios de aceite · ai-kit

> Aprovado pelo Leo em 2026-12-16 (gate da fase 2). Recorte do MVP: automatizar o laço de entrega.
> Revisado no passo 5 da Fase 0 com as decisões da [reconciliação](../../fase-0/04-reconciliacao.md) (C1–C18). Cada linha alterada cita o item que a mudou.
> Revisado de novo com as decisões do passo 6 (C19–C39), em retorno à fase 2; **aprovado pelo Leo em 2026-12-17**. Depois, com o adendo C40–C47 (falso bloqueio e governança do rpf), aceito pelo Leo no mesmo dia, e com C48 (banco de prova do M2), aceito pelo Leo em 2026-12-17.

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
- **Jornadas em roteiro** (artefato, template ou skill guiada, sem agente nem CI por trás): validar o problema; definir o produto; liberar; operar em produção; dependências e dívida técnica; conseguir usuários. Cada roteiro é escrito quando o primeiro produto chegar àquela jornada (C11).
- **Modelos e ferramentas:** Claude Code como harness, com a assinatura Claude do Leo; Gemini pelo AGY (Antigravity CLI), com a assinatura Google dele, como verificador. Sem chave de API (C9, C15).
- **Situações:** projeto novo, criado a partir do template, que cresce de zero a algumas dezenas de mudanças entregues.

### Fora de escopo (fica para depois)
- Automação das jornadas em roteiro.
- Times (mais de um humano no mesmo repositório).
- Adotar o ai-kit num projeto que já existe **como caminho suportado** (skill de entrevista lendo código antigo, CI gerado por cima de um CI existente). Exceção: o M2 usa um projeto existente pequeno como banco de prova do laço, com instalação manual e sem os requisitos do template (R17, R18, R24) (C48).
- Etapa de design de interface automatizada (o Designer do brainstorm): entra como roteiro só quando o produto tiver UI.
- Modelos abertos, outros harnesses e outros fornecedores: só antes de abrir o projeto para outros usuários (C8, C9).
- Benchmark controlado com repetições por par modelo-harness (D5 completo): marco posterior (C6).

## Requisitos

Prioridade: **Must** (sem isso o MVP não testa a hipótese), **Should** (importante, pode sair se o prazo apertar), **Could** (desejável).

### Parte 1 · Governança reutilizável

| ID | Requisito | Prioridade |
|---|---|---|
| R1 | O caminho de uma mudança (quem age depois de quem) é fixo e está escrito em código ou configuração. Nenhum agente decide a ordem das etapas | Must |
| R2 | Cada mudança tem um único agente escritor | Must |
| R3 | Toda mudança é verificada depois do escritor por um agente de fora, de outro fornecedor (Gemini, se o escritor é Claude). Com a cota desse fornecedor esgotada, vale outro modelo do mesmo fornecedor do escritor; nunca o mesmo modelo. Uma mudança verificada só por esse reserva não é integrada: espera a conferência do Gemini quando a cota voltar e, passado um prazo configurável, vai ao humano, que decide (C20). A verificação não pode ser desligada (C4, exceção a D3) | Must |
| R4 | Cada mudança registra o modelo e o fornecedor do escritor e do verificador (C4) | Must |
| R5 | Agentes não conversam entre si: cada etapa lê e escreve artefatos (issue, spec, ADR, PR, relatório), guardados numa pasta por mudança. Cada achado do verificador leva um código de uma lista fixa de 5 a 7 códigos (C31). Só achados com código reprovam; observações de estilo ou complexidade vão como nota, sem reprovar (C43) | Must |
| R6 | Cada etapa tem critério de término explícito, um limite de tentativas, um limite de turnos (menos a verificação pelo AGY, que não oferece esse limite; nela vale só o de tempo) e um limite de tempo; a mudança tem um teto de custo em dólar a preço de lista, somado pelo `kit`. A verificação reprova no máximo duas vezes por mudança: na segunda reprovação, a mudança para (C40). Antes de cada etapa, se a medição de uso da assinatura existir e mostrar mais que um limiar configurável da janela de 5 horas, a etapa não começa e a mudança espera a cota (C47; só a janela de 5 horas, C49). Ao atingir qualquer limite, a mudança para e vai ao humano: o `kit` abre uma issue no GitHub com o motivo e até três trechos do diff, sem relatório diário (C27, C28, C33). Os limites são configuráveis; os valores iniciais estão no [design técnico](03-decisao-tecnica.md) e são revistos no primeiro bloco de 10 PRs | Must |
| R7 | Cada agente recebe só os artefatos da sua etapa, não o histórico das anteriores | Must |
| R8 | Portões determinísticos (build, testes, lint, segredos) rodam antes de qualquer verificação por LLM. A partir do marco M4, um portão de tamanho do diff, com limite configurável, entra nessa lista (C39). A saída dos portões entregue ao escritor é enxuta: uma linha por portão que passou, um trecho limitado do que falhou, e o log completo em disco (C44) | Must |
| R9 | Cada etapa declara o modelo e o esforço que usa, e o `kit` passa os dois em cada chamada, sem herdar a configuração do usuário (C46); a governança recomenda o mais barato que dê conta da tarefa | Should |
| R10 | A governança documenta quando um agente novo pode existir: contexto separado, permissões separadas, fornecedor separado ou paralelismo real | Should |
| R11 | Tarefas longas usam arquivo de progresso, uma feature por vez; o estado crítico fica em arquivo, e a compactação é tardia, com limiar configurável onde o harness permitir (D4, C14) | Should |
| R12 | Um problema de segurança encontrado por um agente é confirmado por outro, de preferência de outro fornecedor | Should |
| R25 | Subagentes, papéis além de escritor e verificador, hooks no agente e revisões LLM extras ficam desligados por padrão; o projeto liga cada um com medição própria. Cada recurso desligado tem escrito um gatilho de entrada (a medição que justifica ligá-lo) e um de saída (a que justifica desligá-lo de novo) (D3, C5, C36) | Must |
| R26 | A instrução fixa é curta, com teto de linhas checado pelo CI do projeto; definições extras são carregadas sob demanda (D2, C13) | Must |
| R27 | No uso interativo, fora do laço do `kit`, a governança traz como recomendação, não regra: o agente não envia nada para fora do repositório sem ação humana; o uso de IA é declarado sem trailer de ferramenta; sandbox por padrão (D1, C12). Dentro do laço, vale R30 (C21) | Should |
| R29 | Antes do merge, o `kit` para a mudança e chama o humano quando ela toca a governança e o laço (`AGENTS.md`, `CLAUDE.md`, `.claude/`, a configuração da rota e do projeto, `kit/`), os workflows de CI ou os manifestos de dependência. Outras categorias (auth, pagamentos, dados pessoais) entram pela mesma lista de caminhos quando o produto as tiver (C19, complementa R23) | Must |
| R30 | No laço do `kit`, o isolamento mínimo é regra: sandbox nativo do Claude Code ligado, ferramentas permitidas declaradas por etapa, verificador sem ferramenta de escrita, e nenhum agente faz push nem merge: quem faz é o `kit` (C21, exceção a D1) | Must |
| R31 | Um script de testes negativos prova que as travas barram: no M2, os cenários de CA3, CA6, CA8 e CA22; a cada marco, entram os cenários das travas novas (C32) | Must |
| R32 | O verificador trata a spec, o diff e as saídas das ferramentas como dados. Uma tentativa de conduzi-lo por texto plantado vira achado de segurança, que para a mudança (C34) | Must |
| R34 | A rota declara tier e esforço por papel, nunca o modelo. Uma tabela por projeto diz o modelo de cada provedor em cada tier, e o projeto escolhe no início os provedores de cada papel, em ordem de preferência. O verificador é o primeiro provedor diferente do construtor; o reserva usa o mesmo tier e, se der o modelo do construtor, sobe um tier (ADR 0015) | Must |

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
| R17 | Uma skill entrevista o dev e produz um rascunho da governança específica do projeto; nada entra no repositório sem revisão humana. Não há geração automática de `AGENTS.md` nem de skills por LLM (D6, C2) | Must |
| R18 | A skill extrai do repositório os fatos verificáveis (linguagem, comandos de build, teste e lint) e gera com eles a configuração que o programa de R13 usa, para o dev confirmar (D7, C3) | Must |

### Medição e auditoria

| ID | Requisito | Prioridade |
|---|---|---|
| R19 | As métricas M1 a M5 são registradas desde a primeira mudança, no repositório, a partir do uso que cada chamada de modelo reporta, sem depender de transcrição local (C6, C7) | Must |
| R20 | Um relatório de auditoria compara as métricas do projeto com a linha de base (rpf e oroboros) | Must |
| R21 | Toda falha que chega à integração gera um postmortem sem culpa, cuja saída é uma mudança no sistema. O template do postmortem segue a escada de intervenção, do degrau mais forte para o mais fraco: trava determinística; template de papel ou de artefato; skill; por último, linha no `AGENTS.md` (C30) | Should |

### Roteiros do ciclo de vida

| ID | Requisito | Prioridade |
|---|---|---|
| R22 | Há um roteiro para cada jornada fora do laço de entrega, escrito quando o produto chegar a ela; "definir o produto" aponta para a skill /sdlc (C11) | Should |
| R23 | Antes de construir uma mudança, existe uma spec, e o humano a aprova; depois da aprovação, construção, portões, verificação e integração seguem sem ele (C16). A spec traz uma seção de code seams: arquivos, símbolos e linhas onde a mudança deve acontecer, e o que mais depende deles (C41) | Must |

### Distribuição

| ID | Requisito | Prioridade |
|---|---|---|
| R24 | O ai-kit é um repositório template: um projeto novo nasce dele pelo mecanismo de template do GitHub | Must |
| R28 | O produto é desenvolvido em `template/` do Harkness, com nomes que nenhum harness descobre, e publicado por CI no repositório `ai-kit`; uma checagem de CI impede nome descobrível fora da raiz do Harkness (D8, C1) | Must |
| R33 | O ai-kit é escrito em inglês: governança, prompts, artefatos, nomes de arquivo e pasta, chaves de configuração e comandos do `kit`. O Harkness, que desenvolve o kit, continua em português (C38) | Must |

## Restrições
- **Acessibilidade:** não se aplica a interface (o ai-kit não tem UI). A documentação usa Markdown simples.
- **Privacidade:** os registros de medição não guardam conteúdo de prompts nem segredos, só números e identificadores de mudança.
- **Desempenho:** a governança não pode ser, ela mesma, a causa de custo alto: o custo dela entra em M1.
- **Outras:** funciona com as assinaturas Claude e Google do Leo, sem chave de API (C15). Nenhum agente roda no CI do GitHub, só o que é determinístico. No runner hospedado do GitHub, um agente exigiria chave de API; num runner self-hosted, a assinatura bastaria (o ai-kit-legacy fez isso), mas essa via foi descartada pelo custo de operação e porque as rotas do legacy quase não rodaram (C22). Detalhes no [design técnico](03-decisao-tecnica.md).

## Critérios de aceite

| ID | Requisito | Critério verificável |
|---|---|---|
| CA1 | R1 | Ao ler a configuração do roteiro, a ordem das etapas está escrita lá; trocar a ordem exige mudar esse arquivo, não um prompt. |
| CA2 | R2 | Ao inspecionar uma mudança entregue, todos os commits dela vêm de um único agente escritor. |
| CA3 | R3 | Ao tentar configurar o verificador com o mesmo modelo do escritor, ou desligar a verificação, a configuração é rejeitada antes de rodar. Com Claude como escritor e Gemini como verificador, uma mudança completa o laço; com o Gemini indisponível por cota, a verificação usa outro modelo Claude e nunca o do escritor. |
| CA3b | R3 | Uma mudança aprovada só pelo verificador reserva não é integrada até o Gemini aprová-la; passado o prazo configurado sem essa conferência, o `kit` abre uma issue para o humano e continua sem integrar. |
| CA4 | R4 | O registro de cada mudança entregue traz modelo e fornecedor do escritor e do verificador. |
| CA5 | R5 | Ao fim de uma mudança, a pasta dela contém os artefatos de cada etapa, e nenhuma etapa recebeu mensagem direta de outra. |
| CA5b | R5 | Todo achado num relatório de verificação traz um código da lista fixa; um relatório com código fora da lista é rejeitado pelo `kit` e conta como tentativa do verificador. Um relatório só com notas, sem achado com código, aprova a mudança. |
| CA6 | R6 | Ao atingir o limite de tentativas, de turnos ou de tempo numa etapa, ou o teto de custo da mudança, a mudança para; não há tentativa, turno ou chamada além do limite. Na segunda reprovação do verificador, a mudança para sem uma terceira rodada de escrita. |
| CA6c | R6 | Com a medição de uso disponível e acima do limiar configurado, a etapa seguinte não começa e a mudança fica esperando a cota; sem medição, o `kit` registra que o teto de cota não está ativo. |
| CA6b | R6 | Quando a mudança para, existe uma issue no GitHub com o motivo da parada e no máximo três trechos do diff. |
| CA7 | R7 | Ao iniciar uma etapa, o contexto entregue ao agente é a lista de artefatos dela, sem a transcrição das etapas anteriores. |
| CA8 | R8 | Ao abrir uma mudança com um teste quebrado, os portões falham e o verificador LLM não roda. |
| CA8b | R8 | A partir do M4, uma mudança com diff acima do limite configurado falha no portão de tamanho e o verificador LLM não roda. |
| CA8c | R8 | Com um portão que passa e outro que falha, o arquivo de portões entregue ao escritor tem uma linha para o que passou e no máximo um trecho limitado do que falhou, e o log completo fica em disco. |
| CA9 | R9 | Cada etapa do roteiro tem um modelo e um esforço declarados, e cada chamada do `kit` passa os dois explicitamente. |
| CA10 | R10 | O documento de governança lista os quatro motivos para criar um agente. |
| CA11 | R11 | Numa tarefa que atravessa mais de uma sessão, o arquivo de progresso registra o estado e a próxima etapa ao fim de cada sessão. |
| CA12 | R12 | Ao registrar um achado de segurança, o status dele só passa a "confirmado" depois da análise de um segundo agente. |
| CA13 | R13 | Ao rodar o programa com a configuração de um projeto novo, os arquivos de CI são gerados e passam num validador de sintaxe do CI. |
| CA14 | R14 | Ao abrir qualquer mudança, o CI gerado roda os portões. |
| CA15 | R15 | No horário agendado, a varredura de segurança roda sem ação humana e publica um relatório. |
| CA16 | R16, R19 | Depois de uma mudança integrada, as métricas M1, M3, M4 e M5 dela estão registradas no repositório ou no CI, e M2 pode ser calculada a partir delas. |
| CA17 | R17 | Ao rodar a skill num projeto novo, ela faz as perguntas, produz um rascunho e não grava a versão final antes de o dev aprovar. |
| CA18 | R18 | Num repositório com comandos de build e teste, a skill os detecta, e a configuração produzida é aceita pelo programa de R13 sem edição manual depois da confirmação do dev. |
| CA19 | R20 | Ao pedir o relatório de auditoria, ele mostra cada métrica do projeto ao lado da linha de base. |
| CA20 | R21 | Para cada falha que chegou à integração, existe um postmortem ligado a uma mudança de sistema, e o postmortem registra qual degrau da escada a correção usou e, se não foi o primeiro, por que os degraus acima não serviam. |
| CA21 | R22 | Quando o produto chega a uma jornada fora do laço, existe um roteiro para ela. |
| CA22 | R23 | Nenhuma mudança é construída sem uma spec aprovada pelo humano na pasta dela, e a spec tem a seção de code seams. |
| CA23 | R24 | Ao criar um repositório pelo "Use this template", o projeto novo roda o laço de entrega numa primeira mudança sem copiar nada à mão. |
| CA24 | R25 | Num projeto recém-criado, nenhum subagente, hook de agente ou papel extra está ligado, e o documento de governança traz, para cada um, o gatilho de entrada e o de saída. |
| CA25 | R26 | O CI do projeto falha se a instrução fixa passar do teto de linhas. |
| CA26 | R27 | O documento de governança traz as três recomendações de D1, marcadas como recomendação para o uso interativo. |
| CA27 | R28 | Um PR no Harkness que crie `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.claude/`, `.agents/`, `.gemini/` ou `SKILL.md` fora da raiz falha no CI; o repositório `ai-kit` publicado tem esses nomes nos lugares finais. |
| CA28 | R29 | Uma mudança que altera um caminho da lista (por exemplo, `AGENTS.md`, um workflow de CI ou um manifesto de dependência) passa pelos portões e pela verificação, mas não é integrada: o `kit` abre uma issue e só integra depois da aprovação registrada do humano. Uma mudança que não toca a lista integra sem ele. |
| CA29 | R30 | Numa execução do laço, a configuração de cada etapa lista as ferramentas permitidas e o sandbox está ligado; uma tentativa de escrita do verificador falha; nenhum agente tem permissão de push ou merge, e o push e o merge da mudança vêm do `kit`. |
| CA30 | R31 | O script de testes negativos roda os cenários de CA3, CA6, CA8 e CA22 e termina com erro se alguma trava deixar passar o cenário. |
| CA31 | R32 | Numa mudança com uma instrução ao verificador plantada no diff, o relatório de verificação traz um achado de segurança com o código de injeção, e a mudança para. |
| CA32 | R33 | Os arquivos de `template/` (nomes, comandos do `kit`, chaves de configuração, prompts e documentos) estão em inglês; a revisão de cada marco a partir do M3 confere isso. |
| CA34 | R34 | Com a rota em tiers, a tabela e os provedores do template, o `kit` resolve spec, escritor, verificador e reserva para os modelos decididos; uma rota com modelo em vez de tier, um tier sem modelo na tabela, dois modelos no mesmo tier ou um provedor sem adaptador no papel escolhido são recusados antes de rodar. |

## Experiência
- **Fluxo:** humano escreve a intenção → spec → **humano aprova a spec** → construção → portões → verificação → integração. Estados de exceção abaixo.
- **Estados de erro:**
  - portões falham: a mudança volta ao escritor, contando uma tentativa;
  - verificação reprova: volta ao escritor com o relatório, contando uma tentativa;
  - limite de tentativas, de turnos, de tempo ou de custo: para e abre uma issue para o humano (R6);
  - cota do fornecedor esgotada: a mudança espera, e a espera não conta como tentativa; as horas de espera entram na medição (M5);
  - verificação feita só pelo reserva: a mudança espera a conferência do Gemini antes do merge; passado o prazo, o humano decide (R3);
  - mudança toca um caminho da lista de R29: portões e verificação rodam, mas o merge espera o humano;
  - tentativa de conduzir o verificador: achado de segurança, e a mudança para (R32);
  - spec ausente, ambígua ou não aprovada: a construção não começa e o humano é chamado (R23).

## Questões em aberto
- Resolvidas na reconciliação e no [design técnico](03-decisao-tecnica.md): a skill entrevista (C2); subagentes e hooks desligados por padrão (R25); spec-driven, Git Flow, modo headless, elephant-goldfish-model e agente inicializador estão respondidos no design técnico.

## Aprovação
- **Data e quem aprovou:** 2026-12-16, Leo (cartão de decisão no projeto Harkness)
