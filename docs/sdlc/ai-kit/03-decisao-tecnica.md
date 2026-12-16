# Decisão técnica · ai-kit

**Formato:** RFC completa
**Gatilhos de RFC presentes:** mais de um sistema envolvido (Harkness, repositório `ai-kit`, projeto do usuário, Claude Code, AGY, GitHub Actions); decisão difícil de reverter (formato dos artefatos e das métricas, que os projetos herdam); mais de uma alternativa viável; incerteza técnica capaz de invalidar o plano (modo headless do AGY).

> Passo 5 da Fase 0. **Aprovada pelo Leo em 2026-12-16 (gate da fase 3).** Parte do [PRD revisado](02-prd.md) e das decisões da [reconciliação](../../fase-0/04-reconciliacao.md).

## Contexto

- **PRD:** [PRD](02-prd.md) (R1–R28) e [plano de medição](02-plano-de-medicao.md) (M1–M4).
- **Requisitos que pesam na decisão:** R1 (rota fixa em código ou configuração), R3 (verificador de fora, obrigatório), R6 (limite de tentativas), R7 (só os artefatos da etapa), R19 (métricas no repositório, sem transcrição local), R23 (humano aprova a spec), R28 (D8), e a restrição de C15: nenhum agente roda no CI do GitHub.

## Restrições e dependências

| Sistema, contrato ou dado | Restrição | Impacto |
|---|---|---|
| Claude Code (assinatura Claude) | Modo headless `claude -p --output-format json` devolve o resultado com uso e custo estimado (`total_cost_usd`, `usage`); o nome exato dos campos muda entre versões | É a fonte de M1 do escritor. Spike S2 confirma os campos na versão do Leo |
| AGY, Antigravity CLI (assinatura Google) | Relatos públicos de que `agy -p` trava ou não escreve em stdout quando a saída é redirecionada (issue 318 do `google-antigravity/antigravity-cli`, versão 1.0.6); flags de saída estruturada não confirmadas; o modo print executa ferramentas sem pedir aprovação | **Incerteza decisiva**: se o AGY não roda sem terminal, o verificador não roda sem o humano. Spike S1 |
| Limite de cota das assinaturas | Cota acaba no meio de uma mudança; a do Claude tem janela de 5 horas | Estado "esperando cota", que não conta tentativa (PRD, estados de erro); exceção de cota do verificador (R3) |
| GitHub Actions | Sem chave de API, nenhum agente no CI | O CI gerado roda só portões e o script da varredura; agentes rodam na máquina do Leo |
| Template repository do GitHub | O projeto novo recebe uma cópia sem histórico, sem `git pull` de atualizações | Atualizar o ai-kit num projeto já criado fica fora do MVP; a versão do ai-kit vai registrada no projeto |
| Ambiente do Leo | WSL2 no Windows, Go e Python disponíveis | O programa precisa rodar no WSL sem instalação extra |

## Alternativas

A escolha central é **quem conduz o laço de entrega**.

- **A. Sessão do Claude Code como orquestradora**, seguindo uma skill (o modelo do rpf e do oroboros). A sessão principal despacha subagentes para escrever e chama o AGY pelo Bash para verificar.
- **B. Programa determinístico como orquestrador** (`kit`). Ele lê a rota de um arquivo, chama `claude -p` para escrever e `agy -p` para verificar, roda os portões, grava estado e métricas. Pode ser chamado do terminal ou de dentro de uma sessão do Claude Code.
- **C. GitHub Actions como orquestrador**, com agentes no CI. Descartada por C15: exige chave de API.

| Critério | A. Sessão orquestra | B. Programa orquestra |
|---|---|---|
| R1, rota fixa | Parcial: a ordem está numa skill, mas o modelo pode pular ou repetir etapas | Total: a ordem está em `rota.toml`, e o programa recusa etapa fora de ordem |
| R6, limite de tentativas | Depende de o modelo contar | Contado pelo programa |
| R7, só os artefatos da etapa | Subagente começa limpo, mas a sessão principal acumula o histórico de todas as etapas | Cada chamada de `claude -p` começa limpa com a lista de artefatos |
| R19, métricas | Uso dos subagentes não sai fácil de dentro da sessão; no rpf a medição dependeu da transcrição local | Cada chamada headless devolve o uso; o programa grava em `mudancas/NNN/metricas.json` |
| Custo | A sessão orquestradora consome tokens em toda etapa (no rpf, subagentes foram 75,5% do gasto, e a orquestração o resto) | A orquestração não gasta modelo |
| Complexidade | Baixa: uma skill | Média: um programa pequeno, com teto de tamanho |
| Risco | Baixo de construção; alto de o laço não ser seguido à risca | **Repetir o ai-kit legado**, cujo orquestrador Python determinístico nunca rodou de verdade (coordinator: 114 execuções, todas puladas) |
| Evidência a favor | O rpf entregou com esse modelo e mediu custo caindo | Nenhuma dos quatro repositórios; só a lógica dos requisitos |
| Manutenção | Skill em prosa; deriva sem aviso (deriva de ADRs nos quatro repos) | Código testado, mas é mais uma coisa para manter |

## Abordagem proposta

**Alternativa B, com três travas contra o erro do ai-kit legado:** (1) teto de 800 linhas para o programa, checado no CI do Harkness; (2) o primeiro marco do roadmap é uma única mudança real passando pelo laço, antes de qualquer outra funcionalidade (ADR 0005); (3) nada entra no programa sem um critério de aceite do PRD que o exija.

A diferença em relação ao legado: lá, o orquestrador foi construído inteiro (fases de autonomia, circuit breakers, vários workflows) antes da primeira mudança de produto. Aqui o primeiro marco só existe se uma mudança real passar.

### Componentes e interações

```mermaid
flowchart LR
    H([Leo]) -->|intenção| I[mudancas/NNN/intencao.md]
    I --> S["kit: etapa spec<br/>claude -p"]
    S --> SP[spec.md]
    SP -->|aprova| H
    H -->|kit aprovar NNN| B["kit: etapa escrita<br/>claude -p (escritor)"]
    B --> G["kit: portões<br/>comandos de ai-kit.toml"]
    G -->|falhou| B
    G -->|passou| V["kit: verificação<br/>agy -p (Gemini)"]
    V -->|reprovou| B
    V -->|aprovou| PR[PR + merge]
    PR --> CI[[CI gerado: mesmos portões]]
    B & V & S --> M[(mudancas/NNN/metricas.json)]
```

**Projeto do usuário (o que o `ai-kit` publica):**

| Caminho no projeto | Origem em `template/` | Papel |
|---|---|---|
| `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`) | `AGENTS.md.tmpl`, `CLAUDE.md.tmpl` | Instrução fixa curta (R26), gerada pela skill de entrevista |
| `ai-kit.toml` | `ai-kit.toml.tmpl` | Configuração do projeto: linguagem, comandos de portão, modelos por etapa, limites (R9, R13) |
| `rota.toml` | `rota.toml` | Ordem das etapas, critério de término e limite de tentativas de cada uma (R1, R6) |
| `kit/` | `kit/` | O programa, em Python só com biblioteca padrão (TOML via `tomllib`) |
| `kit/prompts/` | `kit/prompts/` | Prompt de cada etapa (spec, escritor, verificador), lidos pelo programa, não descobertos pelo harness |
| `.claude/skills/governanca-do-projeto/SKILL.md` | `claude/skills/governanca-do-projeto/SKILL.md.tmpl` | Skill de entrevista (R17, R18) |
| `governanca/` | `governanca/` | Documentos não normativos: os quatro motivos para um agente novo (R10), recomendações de D1 (R27), template de postmortem (R21) |
| `mudancas/NNN/` | criada pelo `kit` | Pasta por mudança (R5): `intencao.md`, `spec.md`, `aprovacao.md`, `portoes.md`, `verificacao-N.md`, `metricas.json` |
| `.github/workflows/` | gerado por `kit gerar-ci` | Portões em todo PR (R14), varredura agendada (R15) e checagem do teto da instrução fixa (R26) |

**Comandos do `kit`:**

| Comando | Faz | Requisitos |
|---|---|---|
| `kit nova "<intenção>"` | Cria `mudancas/NNN/` e a branch `mudanca/NNN` | R5 |
| `kit avancar NNN` | Roda a próxima etapa da rota; recusa se a anterior não terminou | R1, R6, R7 |
| `kit aprovar NNN` | Registra a aprovação humana da spec | R23 |
| `kit gerar-ci` | Gera os workflows a partir de `ai-kit.toml` | R13–R15 |
| `kit relatorio` | Calcula M1–M4 de todas as mudanças e compara com a linha de base | R20 |

### Respostas às perguntas do brainstorm

| Pergunta | Resposta |
|---|---|
| Spec-driven development? | Sim, na forma mínima: uma `spec.md` por mudança, aprovada pelo humano (R23). Sem Spec Kit nem fases de plano e tarefas, que o oroboros usava e o MVP não precisa |
| Git Flow? | Não. Trunk-based: `main` e uma branch curta por mudança, mesclada por PR quando portões e verificação passam. Git Flow existe para versões paralelas, e um dev solo com mudanças pequenas não tem esse problema |
| Subagentes? | Desligados por padrão (R25). O escritor é uma chamada headless, não um subagente |
| Hooks? | Desligados por padrão (R25). Os portões rodam no `kit` e no CI, não como hook no agente |
| Modo headless? | Sim: é como o `kit` chama os dois modelos |
| Elephant-goldfish-model? | O escritor é "goldfish" (contexto limpo por etapa, R7); a memória do projeto mora nos artefatos e no repositório, não no agente |
| Agente "inicializador"? | Não é um agente: é a skill de entrevista mais `kit gerar-ci`, rodadas uma vez no projeto novo |

### Mudanças necessárias no Harkness (dev)

- `template/` com os arquivos acima, com nomes não descobríveis (R28).
- `template/PUBLICAR.toml`: mapa de renomeação de `template/` para o `ai-kit`.
- Workflow de publicação: a cada merge em `main` que toque `template/`, aplica o mapa e publica no repositório `ai-kit` (precisa de um token com escrita no `ai-kit`, guardado como segredo do Harkness).
- Workflow de checagem: nomes descobríveis fora da raiz (lista em ADR 0001), teto de linhas do `kit` e consistência de ADRs (ADR 0008).

### Tratamento de falhas

| Falha | O que o `kit` faz |
|---|---|
| Portão falha | Volta ao escritor com `portoes.md`; conta tentativa |
| Verificador reprova | Volta ao escritor com `verificacao-N.md`; conta tentativa |
| Limite de tentativas | Para, marca a mudança como `parada` e avisa o humano (R6) |
| Cota do Claude esgotada | Marca `esperando-cota` com o horário informado; não conta tentativa |
| Cota do Gemini esgotada ou AGY falha | Usa o verificador reserva de `ai-kit.toml` (outro modelo Claude, nunca o do escritor) e registra isso em `metricas.json` (R3, R4) |
| AGY trava sem terminal | Tempo limite por etapa; ao estourar, trata como falha do verificador (linha acima) |
| CI do PR falha depois da verificação local | Volta ao escritor; conta tentativa |
| Correção ou reversão de uma mudança já integrada | A nova mudança declara `corrige = "NNN"` na intenção; `kit relatorio` usa isso para M4, e a mudança corrigida pede postmortem (R21) |

### Migrações

Nenhuma no MVP: não há projeto usando o ai-kit. Atualizar um projeto já criado para uma versão nova do ai-kit fica fora do MVP; `ai-kit.toml` guarda a versão de origem para isso ser possível depois.

## Spikes

| Pergunta | Tempo limite | Resultado |
|---|---|---|
| S1. O AGY roda chamado por outro programa, sem terminal, devolvendo o veredito em stdout e o uso de tokens? Se não, um pseudo-terminal resolve? | 2 horas, na máquina do Leo, no início do marco 1 | _a fazer_. Se falhar, o verificador do MVP passa a ser o reserva (outro modelo Claude) até o AGY funcionar, e isso volta ao Leo como decisão |
| S2. Quais campos de uso `claude -p --output-format json` devolve na versão instalada, inclusive com assinatura? | 30 minutos, mesmo momento | _a fazer_ |

## Decisão

- **Abordagem escolhida:** alternativa B, programa `kit` em Python com biblioteca padrão, com as três travas.
- **Justificativa:** é a única que cumpre R1, R6, R7 e R19 por construção, sem gastar modelo para orquestrar. O risco de repetir o legado fica contido pelo teto de tamanho e pelo primeiro marco.
- **Riscos aceitos:** o AGY pode não rodar sem terminal (S1); a evidência a favor de B é de lógica, não de uso; os tokens do Gemini podem não ser reportados, o que deixaria M1 parcial para a etapa de verificação.
- **Questões pendentes:** produto real do marco 2 (ver [roadmap](../../roadmap.md)).
- **Revisores e comentários:** —
- **Data e quem aprovou:** 2026-12-16, Leo (cartão de decisão no projeto Harkness)
