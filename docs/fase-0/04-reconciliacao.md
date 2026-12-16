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
