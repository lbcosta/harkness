# Reconciliação: PRD do ai-kit × retrospectiva × D1–D8

> Passo 4 da Fase 0. Cruza o [PRD aprovado](../sdlc/ai-kit/02-prd.md) (passo 3, feito sem olhar a pesquisa) com a retrospectiva dos quatro repositórios (passo 1), a engenharia reversa do ai-kit legado (passo 2) e as decisões D1–D8 de `lbcosta/harkness-research`, `research/01-landscape/decisoes.md`.
>
> Cada conflito traz uma recomendação. **Nada aqui está decidido**: o Leo decide cada item, e o passo 5 aplica as decisões ao PRD, ao design técnico e ao roadmap.

## Fontes e como pesam

| Fonte | O que é | Peso |
|---|---|---|
| PRD (passo 3) | Brainstorm do Leo organizado pelo /sdlc | Intenção do produto, não evidência |
| D1–D8 | Decisões do Leo sobre a pesquisa de landscape | Decisão já tomada; só reabre com motivo |
| Passo 1 (`research/02-retrospectiva/sintese.md`) | Quatro repositórios do mesmo mantenedor | Quase tudo **hipótese**; sobe a **indicativa** só onde converge com evidência externa |
| Passo 2 (`research/02-retrospectiva/ai-kit-legacy-engenharia-reversa.md`) | O que o ai-kit legado tinha e o que de fato rodou | Fatos de uso (execuções do Actions), um só projeto |

## Resumo

| # | Conflito | Tipo | Recomendação curta |
|---|---|---|---|
| C1 | D8 (separar governança de dev e de produto) não aparece no PRD | Lacuna | Adicionar requisito Must |
| C2 | R17 "gera" × D6 entrevista com revisão obrigatória | Conflito | Adotar D6 e fechar a questão em aberto do PRD |
| C3 | D7 (extrair fatos do repositório) ausente | Lacuna | Fundir em R17/R18 |
| C4 | Escritor + verificador obrigatórios (R2, R3, R12) × D3 (revisores e subagentes desligados por padrão) | **Conflito real** | Verificador ligado por padrão, por exceção explícita a D3; demais papéis desligados |
| C5 | R8 portões determinísticos × D3 "gates de qualidade desligados" | Ambiguidade | Separar portões de CI (ligados) de gates no lado do agente (desligados) |
| C6 | Medição do PRD (M1–M4 sobre o próprio projeto) × D5 (benchmark por par modelo-harness) | **Conflito real** | MVP mede produção (M1–M4); benchmark controlado vira marco posterior |
| C7 | Onde e como medir: a única medição real usou transcrição local | Risco | Medir a partir do que o CI vê, sem depender da máquina |
| C8 | Modelos abertos (visão) × PRD só fala de Claude e Gemini | Lacuna | Não bloquear abertos no desenho; não testá-los no MVP |
| C9 | Quais harnesses (questão em aberto 3 e 4 de decisoes.md) | Decisão pendente | Claude Code no MVP; demais harnesses depois |
| C10 | Tamanho do MVP: 24 requisitos × lição do ai-kit legado | **Conflito real** | Primeiro marco = uma mudança real ponta a ponta; cortar ou adiar Shoulds |
| C11 | R22 (seis roteiros Must) × "provar antes de adicionar" | Conflito | Rebaixar R22 a Should, roteiros entram sob demanda |
| C12 | D1 (recomendações de segurança) ausente | Lacuna | Adicionar à governança reutilizável como recomendação |
| C13 | D2 (defaults enxutos, instrução curta) ausente | Lacuna | Adicionar requisito com teto verificável |
| C14 | D4 (compactação tardia, estado em arquivo) só parcialmente coberto por R11 | Lacuna | Fundir em R11 |
| C15 | Assinatura × chave de API para agentes no CI | Risco | Decidir no design técnico, com o custo explícito |
| C16 | Humano fora do laço (oroboros) × PRD sem ponto de revisão humana | **Conflito real** | Humano aprova a spec; o resto segue automático |
| C17 | R21 postmortem por falha × custo de cada um | Ajuste | Postmortem curto, com template, só para falha que chega à integração |
| C18 | ADRs que ficam atrás da regra em vigor | Lacuna | Checagem no CI do Harkness, não do ai-kit |

---

## Conflitos

### C1. Separar a governança de desenvolvimento da do produto (D8)

- **PRD:** silencioso. Fala do ai-kit como repositório template (R24), não de como ele é desenvolvido.
- **Evidência:** os dois templates anteriores misturaram as duas governanças (passo 1, seção 2; kit #261). D8 nasceu disso.
- **Decisão já tomada:** D8 (`template/` com nomes não descobríveis, CI publica em `ai-kit`, checagem bloqueia nomes descobríveis).
- **Recomendação:** adicionar ao PRD um requisito Must de distribuição: "o produto é desenvolvido em `template/` com nomes não descobríveis e publicado por CI no repositório `ai-kit`; uma checagem impede nome descobrível fora da raiz". CA23 continua valendo sobre o `ai-kit` publicado.
- **Custo:** um job de publicação e uma checagem a mais no CI do Harkness.

### C2. A skill gera sozinha ou entrevista? (R17 × D6)

- **PRD:** R17 diz "uma skill gera a governança específica"; a questão em aberto do PRD já pergunta isso.
- **Evidência:** skills e `AGENTS.md` gerados por LLM rendem menos que os escritos por humanos (sustentada/indicativa em decisoes.md). O rpf e o oroboros tinham entrevista no lugar de geração (passo 1, seção 3).
- **Decisão já tomada:** D6.
- **Recomendação:** reescrever R17 como "uma skill entrevista o dev e produz um rascunho da governança específica; nada entra no repositório sem revisão humana". CA17 passa a exigir que o rascunho fique pendente até a aprovação do dev.

### C3. Extrair fatos do repositório (D7)

- **PRD:** R18 gera a configuração do CI, mas não diz de onde vêm os comandos.
- **Decisão já tomada:** D7.
- **Recomendação:** R18 passa a dizer que a skill lê do repositório os fatos verificáveis (comandos de build, teste, lint, linguagem) e os põe no rascunho para o dev confirmar. Sobe de Should para Must, porque CA23 (projeto novo roda sem copiar nada à mão) depende disso.

### C4. Verificador obrigatório × D3 (o conflito central)

- **PRD:** R2 (um escritor), R3 (verificador nunca do mesmo modelo, Must), R12 (achado de segurança confirmado por outro agente). O fluxo inteiro tem um verificador LLM.
- **Decisão já tomada:** D3 deixa **revisores automáticos e subagentes desligados por padrão**, ligados só com medição própria.
- **Evidência:**
  - Os quatro repositórios usam papéis isolados com revisor de outro modelo, e nenhum mediu o ganho (passo 1, seção 3). Hipótese.
  - No rpf, subagentes foram 75,5% do gasto (indicativa, converge com HarnessTax).
  - O rpf mostra verificação pegando falha real (relatório da sessão 7: duas rodadas por falha de CI de verdade). Uma instância.
  - No ai-kit legado, o workflow `review-gates` teve 32 sucessos em 233 execuções (passo 2), ou seja, o gate automático mais travou do que filtrou.
- **Por que é conflito real:** a hipótese do produto (custo por mudança e taxa de falha não crescem) depende de alguém pegar erro sem o humano ler o código. Tirar o verificador por padrão esvazia a hipótese; mantê-lo contradiz D3 sem medição.
- **Recomendação:** exceção explícita e única a D3: **o verificador fica ligado por padrão no laço de entrega**, porque o M3 e o M4 do plano de medição são justamente a medição própria que D3 exige. Todo o resto continua desligado por padrão: tester e documenter separados, subagentes de exploração, R12 (confirmação por segundo agente) só quando a varredura de segurança achar algo. Registrar em ADR, com critério de reversão: se após 30 PRs o M4 não for melhor que a linha de base, o verificador vira opcional.
- **Alternativas:** (a) seguir D3 à risca e deixar o verificador opcional, aceitando que o MVP testa outra hipótese; (b) manter os quatro papéis do rpf, contra D3 e contra o custo medido.

### C5. Portões determinísticos × "gates de qualidade" de D3

- **PRD:** R8 e R14 põem build, testes, lint e segredos no CI antes de qualquer LLM.
- **D3:** "gates de qualidade desligados por padrão". O texto não separa CI de hooks no agente.
- **Evidência:** no ai-kit legado, os gates que falharam eram LLM e fallback de gates (F41); o CI determinístico funcionou (ci: 227 sucessos em 281).
- **Recomendação:** esclarecer D3 por escrito: portões determinísticos do CI ficam sempre ligados (são baratos e não usam modelo); o que fica desligado por padrão são gates no lado do agente (hooks que rodam a cada ação, revisões LLM extras).

### C6. O que o CI mede: produção ou benchmark? (D5 × plano de medição)

- **PRD/plano:** M1 custo por PR mesclado, M2 tendência, M3 rodadas de verificação, M4 taxa de falha; medidos nas mudanças reais do projeto.
- **D5:** custo e sucesso **por par modelo-harness**, com versões, orçamento e repetições. Isso é um benchmark controlado (mesma tarefa, várias rodadas), não a telemetria das mudanças reais. A questão em aberto 1 de decisoes.md ("contra o que o CI mede") nunca foi respondida.
- **Recomendação:** responder a questão 1 assim: **no MVP, o CI mede as mudanças reais do projeto (M1–M4), registrando em cada uma o modelo, a versão do harness e o papel**. Isso já dá custo e sucesso por par modelo-harness, sem repetição controlada. O benchmark com repetições sobre issues já fechadas entra como marco posterior do roadmap, quando houver mudanças suficientes para servir de conjunto de tarefas. Responde também a questão 2 (orçamento): no MVP, a medição não gasta chamada de modelo a mais.
- **Custo:** sem repetição, a comparação entre pares é observacional e confundida pela dificuldade de cada mudança. Fica marcada como indicativa no relatório de auditoria.

### C7. Onde a medição vive

- **PRD:** R19 já diz "no repositório ou no CI, não na máquina".
- **Evidência:** a única medição real (rpf) leu transcrições locais do Claude Code; o oroboros, rodando na nuvem, ficou sem medição (passo 1).
- **Recomendação:** manter R19 e acrescentar ao design técnico (passo 5) que o custo vem de uma fonte que o CI enxerga (uso reportado pelo próprio harness em modo headless, ou fatura da API por chave dedicada). Se a única fonte possível for a transcrição local, o MVP não cumpre R19 e isso precisa ser dito antes da Fase 1.

### C8. Modelos abertos

- **Visão (decisoes.md):** atende modelos de fronteira e abertos; D5 existe porque o harness pesa mais nos abertos.
- **PRD:** só R4 (Claude constrói, Gemini verifica).
- **Evidência:** a experiência do Leo com vários fornecedores é o ai-kit legado, com poucas execuções (passo 1, tensão 4).
- **Recomendação:** no MVP, o desenho não pode impedir modelo aberto (modelo é configuração por etapa, R9), mas nenhum critério de aceite exige rodar um. Testar um modelo aberto vira marco do roadmap.

### C9. Quais harnesses

- **Em aberto:** questões 3 e 4 de decisoes.md.
- **PRD:** "funciona com as assinaturas e ferramentas que ele já usa".
- **Recomendação:** MVP suporta Claude Code como harness do escritor, e o verificador de outro fornecedor roda via CLI ou API daquele fornecedor. A lista de nomes descobríveis bloqueada pela checagem de D8 começa com os do Claude Code e os genéricos (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `SKILL.md`, `GEMINI.md`, `.github/copilot-instructions.md`) e cresce quando entrar outro harness.

### C10. Tamanho do MVP

- **PRD:** 24 requisitos (17 Must), três partes, medição, auditoria e seis roteiros.
- **Evidência:** o ai-kit legado construiu a plataforma antes de usar a rota: 15,5 mil linhas de Python contra 624 de Go, dois tickets de produto, fase de autonomia que falhou (F23), 15 funcionalidades nunca usadas (passo 2). É o achado mais forte da retrospectiva sobre risco do próprio Harkness.
- **Recomendação:** adotar "provar antes de adicionar" como regra do Harkness. O primeiro marco do roadmap é **uma mudança real de um produto real passando pelo laço inteiro** (intenção → spec → construção → portões → verificação → integração, com M1 registrado). Cada requisito além desse mínimo entra num marco seguinte, depois que o anterior rodou. Isso muda a leitura de "Must": Must continua sendo "sem isso não testa a hipótese", mas não significa "tudo no primeiro marco".

### C11. Seis roteiros como Must (R22)

- **PRD:** R22 Must, CA21 exige os seis.
- **Conflito:** os roteiros não testam a hipótese do laço de entrega; são o tipo de coisa que o ai-kit legado escreveu e não usou.
- **Recomendação:** rebaixar R22 a Should e escrever cada roteiro quando o produto da Fase 2 chegar àquela jornada. Exceção: o roteiro "definir o produto" já existe na prática (a skill /sdlc) e pode ser só apontado.

### C12. Recomendações de segurança (D1)

- **PRD:** ausente.
- **Recomendação:** acrescentar à Parte 1, como Should e como recomendação (não regra): o agente não envia nada para fora do repositório sem ação humana; uso de IA declarado sem trailer de ferramenta; sandbox por padrão. Lembrete do passo 1: no oroboros, um `npx` não revisado foi corrigido só em prosa (ADR 0020), o que reforça transformar o que der em checagem.

### C13. Defaults enxutos (D2)

- **PRD:** a restrição de desempenho diz que a governança não pode causar custo alto, mas sem regra.
- **Evidência:** sustentada para custo (decisoes.md).
- **Recomendação:** requisito Must na Parte 1: instrução fixa curta, com teto de linhas checado no CI do projeto gerado (o ai-kit legado tinha teto de 100 linhas no `AGENTS.md`, e essa checagem funcionou), definições extras carregadas sob demanda.

### C14. Compactação e estado em arquivo (D4)

- **PRD:** R11 cobre o arquivo de progresso, não a compactação.
- **Recomendação:** fundir D4 em R11 ("estado crítico em arquivo; compactação tardia com limiar configurável onde o harness permitir"). Fica Should, porque depende do harness.

### C15. Assinatura × chave de API

- **PRD:** "funciona com as assinaturas que o Leo já usa"; estado de erro "cota esgotada".
- **Risco:** agente rodando no CI normalmente exige chave de API; usar assinatura pessoal em automação pode bater nos termos do fornecedor e no limite de 5 horas. O ai-kit legado sofreu com cota.
- **Recomendação:** decidir no design técnico (passo 5), com duas colunas de custo: laço rodando localmente com assinatura (custo marginal zero, M1 medido em tokens) e laço no CI com chave de API (custo em dólar). Preciso que você diga qual dos dois o MVP assume.

### C16. Onde o humano entra

- **PRD:** o humano escreve a intenção e é chamado no limite de tentativas ou com spec ambígua. Não aprova nada no caminho feliz.
- **Evidência:** o oroboros tinha governança de agentes forte e ficou com desempenho ruim da aplicação; o contraste com o rpf é a falta de revisão humana e de medição (sua explicação, passo 1, seção 0). Hipótese, uma instância.
- **Recomendação:** o humano aprova a spec antes da construção (R23 ganha "aprovada pelo humano"); código, portões e verificação seguem automáticos. É um ponto barato (ler uma spec, não um diff) e cobre o tipo de falha do oroboros, que foi de produto e desempenho, não de código quebrado.
- **Alternativa:** deixar sem checkpoint e confiar no M4. Mais barato, mas M4 não pega desempenho ruim que nenhum teste cobre.

### C17. Custo do postmortem (R21)

- **Recomendação:** manter R21 como Should, com um template de cinco linhas e saída obrigatória numa mudança de sistema (teste, regra ou hook). Só para falhas que chegam à integração, como já está.

### C18. ADRs atrás da regra

- **Evidência:** deriva de ADRs nos quatro repositórios (passo 1, tensão 5).
- **Recomendação:** vale para o Harkness, não necessariamente para o ai-kit: uma checagem simples no CI do Harkness que falha quando uma regra cita um ADR marcado como substituído. Entra no passo 5 como ADR do próprio Harkness. Para o ai-kit, fica de fora do MVP.

---

## O que muda no PRD se tudo for aceito

- Novos: requisito de D8 (C1), de D2 (C13), recomendações de D1 (C12).
- Reescritos: R17 (C2), R18 sobe a Must (C3), R11 absorve D4 (C14), R23 ganha aprovação humana da spec (C16).
- Rebaixado: R22 a Should (C11).
- Mantidos com ADR de exceção: R3 e o verificador ligado por padrão (C4).
- Questões em aberto de decisoes.md respondidas: 1 e 2 (C6), 3 e 4 (C9).
- Roadmap: primeiro marco = uma mudança real ponta a ponta (C10); benchmark controlado e modelo aberto como marcos posteriores (C6, C8).

## Decisões do Leo

Decidido pelo Leo em 2026-12-16. Onde não há nota, vale a recomendação do item.

| # | Decisão | Data |
|---|---|---|
| C1–C3, C5–C7, C10–C14, C16–C18 | Recomendação aceita como está | 2026-12-16 |
| C4 | **Verificador obrigatório em toda entrega, sem critério de reversão.** Depois do escritor, alguém de fora verifica, como um PR reviewer. O verificador é sempre de outra família de modelo e, de preferência, de outro fornecedor. Fica registrado como exceção a D3 (em ADR no passo 5); os demais papéis seguem desligados por padrão. | 2026-12-16 |
| C4 (exceção de cota) | Se a cota do Gemini acabar, a verificação pode usar outro modelo do mesmo fornecedor do escritor (por exemplo, Sonnet verificando Opus), para não desperdiçar a assinatura. Nunca o mesmo modelo (R3 continua). | 2026-12-16 |
| C8 | Modelo aberto só num marco distante, logo antes de abrir o projeto para outros usuários (open source). Até lá, só Claude e Gemini. | 2026-12-16 |
| C9 | Harness do MVP: Claude Code, que chama o Gemini para verificar. Nenhum outro harness ou fornecedor por enquanto. | 2026-12-16 |
| C15 | Agentes rodam com as assinaturas do Leo: Claude Code com a assinatura Claude e o Gemini pelo AGY (Antigravity), que consome a cota dele como no uso normal. Sem chave de API no MVP. O Leo conferiu que os termos permitem esse uso. | 2026-12-16 |

### Consequências a tratar no passo 5

- **C4 sem reversão:** M3 e M4 continuam sendo medidos, mas não decidem mais se o verificador fica; servem só para ajustar como ele trabalha.
- **Exceção de cota do C4:** cada mudança registra o modelo e o fornecedor do verificador, para que o relatório de auditoria compare M3 e M4 entre verificação por outro fornecedor e pelo mesmo.
- **C15 com assinaturas:** M1 continua em dólar a preço de lista, calculado a partir dos tokens que cada chamada reporta (é a mesma base da linha de base do rpf, que também usava assinatura); o consumo de cota fica registrado ao lado. (Ajustado no passo 5: a primeira redação dizia "em tokens, não em dólar", o que tiraria M1 da base da linha de base.) Agente rodando no CI do GitHub precisaria de chave de API, então o CI gerado roda só o que é determinístico, e as etapas com agente (incluindo a parte de agente da varredura de R15) rodam fora dele.

---

## Passo 6: comparativo com o workflow do ai-kit-legacy (C19–C39)

> Passo 6 da Fase 0, acrescentado em 2026-12-16. Origem: `lbcosta/harkness-research`, `research/03-comparativo-workflow-legacy/comparativo.md` (PR 7 daquele repositório), que compara o documento oficial do workflow do ai-kit-legacy (v1.0) com o estado do Harkness depois do passo 5. Cada item abaixo é uma ideia do comparativo (IDE-01 a IDE-21, na mesma ordem), já **decidida pelo Leo em 2026-12-16**, um cartão por ideia. A justificativa completa de cada uma está no comparativo.
>
> Como no passo 5, o próximo passo aplica as decisões ao PRD, ao design técnico, às ADRs e ao roadmap, com o Leo, pela skill /sdlc (retorno do dossiê do ai-kit às fases 2 e 3). Nada disso foi feito ainda.

### Decisões

| # | Ideia do comparativo | Decisão do Leo | Reabre |
|---|---|---|---|
| C19 | IDE-01. Escalonamento por caminho: o `kit/`, o `rota.toml` e os prompts ficam no repositório que o escritor edita, e a mudança integra sem o humano | **Adaptar.** Antes do merge, o `kit` para e chama o Leo quando a mudança toca a governança e o laço (`AGENTS.md`, `CLAUDE.md`, `.claude/`, configuração de rota e do projeto, `kit/`), workflows de CI ou manifestos de dependência. Outras categorias (auth, pagamentos, dados pessoais) entram pelo mesmo mecanismo quando o produto as tiver | ADR 0006, R23 (C16) |
| C20 | IDE-02. Verificação pelo reserva do mesmo fornecedor | **Adaptar.** O reserva verifica, mas o merge espera a conferência do Gemini quando a cota voltar; passado um prazo configurável, o Leo decide | Exceção de cota da ADR 0002, R3 (C4) |
| C21 | IDE-03. Isolamento do laço | **Adaptar.** No laço do `kit`, isolamento mínimo é padrão: sandbox nativo do Claude Code, ferramentas permitidas por etapa, verificador sem escrita, nenhum agente com push ou merge (o `kit` faz). No uso interativo, D1 continua recomendação | D1, R27 (C12) |
| C22 | IDE-04. Agentes no Actions com runner self-hosted | **Manter o `kit` e corrigir o registro.** A alternativa C do design técnico foi descartada por "exige chave de API", mas o legacy rodou agentes no Actions com a assinatura, num runner self-hosted. O motivo correto é o custo de operação e a evidência de que as rotas do legacy quase não rodaram. A mesma imprecisão está na consequência de C15 acima ("Agente rodando no CI do GitHub precisaria de chave de API"), que vale só para o runner hospedado | Texto do design técnico, não a ADR 0007 |
| C23 | IDE-05. Escada de autonomia (humano aprova o merge até haver dados) | **Descartada.** C19 cobre o risco maior | Nada |
| C24 | IDE-06. Gemini escreve a spec | **Descartada por ora.** O Claude continua escrevendo a spec; reavaliar depois do M2 com a métrica de C29 | Nada |
| C25 | IDE-07. Revisão a frio da spec por outra família | **Adiada** até os postmortems mostrarem falhas de spec (contáveis por C31) | Nada |
| C26 | IDE-08. Armadilhas do modo headless | **Adotada** no roteiro dos spikes S1 e S2: negações do `agy` só no stderr com saída 0; sessão do Claude parada por hook também sai com 0 (conferir `permission_denials` e `terminal_reason`); uso real só no evento final; sem `--bare`; memória automática desligada. Registrar também que o `agy -p` rodou sem terminal no runner do legacy em dezembro de 2026 | Nada |
| C27 | IDE-09. Limite de turnos e de tempo por etapa | **Adotada.** Valores iniciais: escritor 60 turnos e 60 minutos; verificador 30 turnos e 30 minutos; spec 20 turnos e 30 minutos. O Leo pediu limites menores que os do legacy (escritor 60 e 90, verificador 30 e 45); os turnos ficaram iguais porque, no rpf, o tester sozinho chegou a 53–59 turnos numa execução, e o escritor do ai-kit faz o trabalho de tester e programmer. Revistos no primeiro bloco de 10 PRs | Nada (detalha R6) |
| C28 | IDE-10. Teto de custo por mudança | **Adaptar.** Teto em dólar a preço de lista, somado pelo `kit`; ao atingir, a mudança para (R6). Valor inicial é suposição, revisto no primeiro bloco de 10 PRs | Nada (detalha R6 e M1) |
| C29 | IDE-11. Cota no plano de medição | **Adotada:** horas bloqueadas por cota viram métrica; a entrada do Gemini conta sem desconto de cache (depende de S1 mostrar que o AGY reporta tokens) | Nada |
| C30 | IDE-12. Escada de intervenção | **Adotada** no template de postmortem: trava determinística, depois template de papel ou artefato, depois skill, por último linha no `AGENTS.md` | Nada (detalha R21) |
| C31 | IDE-13. Taxonomia de achados | **Adotada:** 5 a 7 códigos fixos para cada achado do verificador | Nada (detalha R5 e M3) |
| C32 | IDE-14. Testes negativos | **Adotada:** um script prova que as travas barram (no M2: CA3, CA6, CA8, CA22), crescendo a cada marco | Nada |
| C33 | IDE-15. Aviso ao humano | **Adaptar:** quando a mudança para, o `kit` abre uma issue no GitHub com o motivo e até três trechos do diff. Sem relatório diário | Nada (detalha R6) |
| C34 | IDE-16. Verificador e injeção | **Adotada:** o verificador trata spec, diff e saídas como dados; tentativa de conduzi-lo vira achado de segurança que para a mudança | Nada |
| C35 | IDE-17. Risco dos termos do Claude em uso automático | **Não registrar** (contra a recomendação) | Nada |
| C36 | IDE-18. Gatilhos para recursos desligados | **Adaptar:** gatilho de entrada e de saída escrito para cada recurso desligado por padrão | Nada (detalha R25) |
| C37 | IDE-19. O que o template do GitHub não copia | **Adotada:** listar no design técnico (regras de branch, rótulos, segredos, permissões) e decidir o que o projeto novo precisa para cumprir CA23 | Nada |
| C38 | IDE-20. Idioma do ai-kit | **O ai-kit escreve em inglês, decidido agora** (contra a recomendação de decidir antes do M3). O Harkness continua em português | Nomes em português do design técnico (`rota.toml`, `mudancas/`, `intencao.md`, `aprovacao.md`, `portoes.md`, `verificacao-N.md`, `metricas.json`, `governanca/`) e comandos do `kit` (`nova`, `avancar`, `aprovar`, `gerar-ci`, `relatorio`) |
| C39 | IDE-21. Tamanho do diff | **Adaptar:** portão com valor configurável, no M4 | Nada (acrescenta a R8) |

### Consequências a tratar no próximo passo

- **ADRs novas** (a regra do Harkness proíbe editar a decisão de ADR aceita): parada por caminho antes do merge (C19, complementa a 0006); merge com verificação do reserva espera o Gemini (C20, muda a exceção de cota da 0002); isolamento mínimo do laço (C21, exceção a D1); ai-kit em inglês (C38).
- **PRD:** novo requisito Must para C19; R3 com a espera de C20; R27 separa o laço (regra) do uso interativo (recomendação) por C21; R6 ganha limite de turnos, tempo, custo e o meio de aviso (C27, C28, C33); R21 com a escada (C30); R5 e M3 com a taxonomia (C31); R25 com os gatilhos (C36); requisito de idioma (C38); R8 ganha o portão de diff no M4 (C39). Critérios de aceite para cada um, e um critério para o script de testes negativos (C32).
- **Plano de medição:** horas bloqueadas por cota e a convenção do Gemini (C29).
- **Design técnico:** motivo da alternativa C (C22); roteiro dos spikes (C26); lista do que o template não copia (C37); nomes em inglês (C38); quem faz push e merge (C21).
- **Roadmap:** C26 no M1; C19–C21, C27, C28, C31–C34 e C29 no M2; C37 e C38 no M3; C30, C36 e C39 no M4.

## Passo 6, adendo: falso bloqueio do verificador e governança do rpf (C40–C47)

> Acrescentado em 2026-12-17, durante a revisão do design técnico. O Leo apontou que, do jeito que estava, o `verifier:false-block` só podia ser marcado depois de a mudança gastar todas as tentativas ou a cota, e propôs duas saídas: reduzir o limite de rodadas com a ajuda dos "Code seams" do rpf, e um teto de cota antecipado por janela (por exemplo, 85% da janela de 5 horas). Pediu que as propostas fossem avaliadas, não aceitas sem crítica, e que a governança do `lbcosta/rpf-project` fosse revisada atrás de soluções que o Harkness deixou passar. A análise foi feita na thread "Aplicar decisões C19–C39 com /sdlc". **As oito recomendações foram aceitas pelo Leo em 2026-12-17.**

### Decisões

| # | Ideia | Evidência | Decisão do Leo | Afeta |
|---|---|---|---|---|
| C40 | Limite de rodadas de verificação: no máximo 2 reprovações por mudança; na segunda, o `kit` para e abre a issue | O design técnico não dava valor ao limite de tentativas. Os "30" do verificador são turnos por chamada, não rodadas. No rpf, o ticket #8 girou 4 rodadas e gastou US$ 31,83 (40,8% da sessão 2); nas sessões 5 e 6, 100% dos PRs foram aprovados na primeira rodada (`docs/agents/communication.md` do rpf) | **Adotada** | R6, CA6; design técnico |
| C41 | A etapa de spec escreve uma seção `Code seams` na `spec.md` (arquivos, símbolos, linhas, raio de impacto); sem `code-map` por enquanto | ADR 0024 do rpf: da sessão 5 para a 6, consultas de orientação do programmer -50%, turnos de subagente por PR -18% (7 PRs, com outras mudanças juntas: evidência fraca). O `code-map` do rpf depende de `go list`; o ai-kit serve a qualquer stack | **Adotada** (code-map adiado) | R23, CA22; design técnico |
| C42 | Não reduzir os limites de turnos agora | No rpf, o tester sozinho chegou a 53–59 turnos; turnos não limitam o falso bloqueio, rodadas sim (C40). Revistos no primeiro bloco de 10 PRs (C27) | **Mantidos** | Nada |
| C43 | Só achados objetivos bloqueiam: os 6 códigos da taxonomia reprovam; estilo e complexidade viram nota, sem reprovação | rpf, onda 3 da ADR 0018 e ADR 0019: 40,6% da sessão 3 (US$ 43,94) foram para micro-tickets nascidos de achados não bloqueantes; o revisor passou a bloquear só por critério objetivo | **Adotada** | R5, CA5b; design técnico |
| C44 | Saída enxuta dos portões: uma linha quando passa, trecho limitado quando falha, log completo em disco | rpf, ADR 0018: texto do `make` -86,3% da sessão 1 para a 2 | **Adotada** | R8; design técnico |
| C45 | Reverificação incremental: da segunda rodada em diante, o verificador lê o próprio veredito anterior e o diff novo | rpf, `communication.md` §4: na sessão 2, cada rodada relia o diff inteiro (76 k–111 k caracteres) | **Adotada** | Design técnico |
| C46 | Modelo e esforço fixados: o `kit` passa os dois em cada chamada | rpf, `models.md`: um `fable` e um `xhigh` do nível do usuário vazaram para a sessão | **Adotada** | R9, CA9; design técnico |
| C47 | Teto de cota antecipado: antes de cada etapa, se a medição mostrar uso acima de 85% (configurável) da janela de 5 horas ou do limite semanal, a etapa não começa e a mudança vai para `waiting-quota`; sem medição, vale só o teto de US$ 15 | O modo headless do Claude emite um evento de limite com status, mas há relato (julho de 2026) de que vem sem a porcentagem; a porcentagem aparece na linha de status para Pro/Max e num endpoint não documentado. Nada oficial; do AGY, nada. Uma chamada sozinha pode passar do teto | **Adotada**, condicionada aos spikes S1 e S2 | R6; plano de medição (M5); design técnico, spikes |

### Consequências

- **PRD:** R5 (achados bloqueantes e notas), R6 (2 reprovações e teto de cota), R8 (saída enxuta), R9 (modelo e esforço), R23 (seams na spec), com os critérios de aceite.
- **Design técnico:** limites (C40, C47), taxonomia (C43), seams (C41), saída dos portões (C44), reverificação (C45), chamadas (C46), spikes (C47).
- **Roadmap:** C40, C41, C43–C46 no M2; C47 depende de S1 e S2 (M1) e entra no M2 se a medição existir.

## Adendo: banco de prova do M2 (C48)

> Acrescentado em 2026-12-17, na escolha do produto do M2 (thread "Escolher a primeira mudança no imagin3d"). O Leo escolheu o `lbcosta/imagin3d` e perguntou como aplicar o ai-kit num produto se ele ainda não existe, e como testar num escopo pequeno se o PRD não aceita um projeto existente. **Aceito pelo Leo em 2026-12-17.**

| # | Problema | Evidência | Decisão do Leo | Afeta |
|---|---|---|---|---|
| C48 | O roadmap amarrava o produto do M2 ao do M5 (produto novo), e o PRD punha "projeto existente" fora de escopo sem dizer por quê. Um produto novo no M2 exigiria definir o produto e ter o template, que só chega no M3. O roadmap também não dizia onde o `kit` vive no M2 | Roadmap, linha "Pendente com o Leo"; PRD, "Fora de escopo"; ADR 0005 (o kit nasce junto da primeira mudança real); `template/` ainda não existe | **Adotada:** o `kit` do M2 é construído no Harkness e instalado à mão num projeto existente pequeno (o imagin3d). O fora de escopo do PRD passa a valer para a adoção como caminho suportado, com exceção do banco de prova do M2. O M5 continua com um produto novo, a escolher antes dele. As métricas do M2 ficam fora da comparação com a linha de base | Roadmap (M2 e pendências), PRD (fora de escopo), plano de medição, painel |

## Adendo: teto de cota só na janela de 5 horas (C49)

> Acrescentado em 2026-12-17, durante a fatia 5 do M2 (thread "Construir o kit mínimo do M2"). **Decidido pelo Leo em 2026-12-17.**

| # | Ajuste | Evidência | Decisão do Leo | Afeta |
|---|---|---|---|---|
| C49 | Revisa o C47: o teto de cota antecipado (`stop_at_percent`, 85%) vale só para a janela de 5 horas; o limite semanal sai da checagem | Decisão do Leo, sem medição nova. Os spikes mostraram que as duas janelas são legíveis nos dois fornecedores ([resultado](../sdlc/ai-kit/anexos/spikes-m1.md)), então a escolha não vem de falta de medição | **Adotada** | R6; design técnico (limites e teto de cota); `kit` (fatia 5). Plano de medição: sem mudança, M5 continua somando toda espera por cota |

**Consequência a acompanhar:** com o limite semanal fora do teto, uma mudança pode começar uma etapa perto do fim da cota semanal; se a cota acabar no meio da chamada, a etapa falha e conta tentativa, como qualquer falha. Como o `claude -p` informa a cota esgotada ainda não foi visto (fatia 6).
