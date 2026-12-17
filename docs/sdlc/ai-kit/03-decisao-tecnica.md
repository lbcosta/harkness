# Decisão técnica · ai-kit

**Formato:** RFC completa
**Gatilhos de RFC presentes:** mais de um sistema envolvido (Harkness, repositório `ai-kit`, projeto do usuário, Claude Code, AGY, GitHub Actions); decisão difícil de reverter (formato dos artefatos e das métricas, que os projetos herdam); mais de uma alternativa viável; incerteza técnica capaz de invalidar o plano (modo headless do AGY).

> Passo 5 da Fase 0. **Aprovada pelo Leo em 2026-12-16 (gate da fase 3).** Parte do [PRD revisado](02-prd.md) e das decisões da [reconciliação](../../fase-0/04-reconciliacao.md).
> Revisada no retorno à fase 3 com as decisões do passo 6 (C19–C39): nomes em inglês (C38), motivo da alternativa C (C22), isolamento e quem faz push e merge (C21), parada por caminho (C19), espera pelo Gemini (C20), limites e teto (C27, C28), taxonomia (C31), aviso por issue (C33), injeção (C34), testes negativos (C32), gatilhos (C36), escada (C30), roteiro dos spikes (C26), o que o template não copia (C37), portão de diff (C39). Retirado o teto de 800 linhas do `kit` (Leo, 2026-12-17). Depois, o adendo C40–C47 da reconciliação: 2 reprovações, seams na spec, achados bloqueantes e notas, saída enxuta dos portões, reverificação incremental, modelo e esforço fixados, teto de cota antecipado. **Aprovada pelo Leo em 2026-12-17.** Depois, C49: teto de cota só na janela de 5 horas (Leo, 2026-12-17).

## Contexto

- **PRD:** [PRD](02-prd.md) (R1–R33) e [plano de medição](02-plano-de-medicao.md) (M1–M5).
- **Requisitos que pesam na decisão:** R1 (rota fixa em código ou configuração), R3 (verificador de fora, obrigatório, com espera pelo Gemini), R6 (limites e aviso), R7 (só os artefatos da etapa), R19 (métricas no repositório, sem transcrição local), R23 (humano aprova a spec), R28 (D8), R29 (parada por caminho), R30 (isolamento no laço), R33 (inglês), e a restrição de que nenhum agente roda no CI do GitHub.
- **Idioma (C38, R33):** este documento é do Harkness e fica em português; todo nome que vai para o produto (arquivos, pastas, comandos, chaves, estados, códigos) está em inglês.

## Restrições e dependências

| Sistema, contrato ou dado | Restrição | Impacto |
|---|---|---|
| Claude Code (assinatura Claude) | Modo headless `claude -p --output-format json` devolve o resultado com uso e custo estimado (`total_cost_usd`, `usage`); o nome exato dos campos muda entre versões. Uma sessão parada por hook também sai com código 0 (C26) | É a fonte de M1 do escritor. Spike S2 confirma os campos na versão do Leo e o que indica parada |
| AGY, Antigravity CLI (assinatura Google) | Relatos públicos de que `agy -p` trava ou não escreve em stdout quando a saída é redirecionada (issue 318 do `google-antigravity/antigravity-cli`, versão 1.0.6); flags de saída estruturada não confirmadas; o modo print executa ferramentas sem pedir aprovação; negações de ferramenta aparecem só no stderr, com saída 0 (C26). Em contrapartida, o `agy -p` rodou sem terminal no runner do ai-kit-legacy em dezembro de 2026 (C26) | **Incerteza decisiva**: se o AGY não roda sem terminal, ou não pode ser restrito a leitura (R30), o verificador não roda sem o humano. Spike S1 |
| Limite de cota das assinaturas | Cota acaba no meio de uma mudança; a do Claude tem janela de 5 horas | Estado `waiting-quota`, que não conta tentativa e soma horas para M5; exceção de cota do verificador com espera pelo Gemini (R3, C20) |
| GitHub Actions | No runner hospedado, um agente exigiria chave de API. Num runner self-hosted, a assinatura bastaria (o ai-kit-legacy fez isso), mas foi descartado pelo custo de operação e porque as rotas do legacy quase não rodaram (C22) | O CI gerado roda só portões e o script da varredura; agentes rodam na máquina do Leo |
| Template repository do GitHub | O projeto novo recebe uma cópia dos arquivos, sem histórico e sem `git pull` de atualizações. Não copia regras de branch, rótulos, segredos, permissões do Actions nem configurações do repositório (C37, ver seção própria) | Atualizar o ai-kit num projeto já criado fica fora do MVP; a versão do ai-kit vai registrada no projeto; CA23 não pode depender do que não é copiado |
| Ambiente do Leo | WSL2 no Windows, Go e Python disponíveis; `gh` autenticado | O programa precisa rodar no WSL sem instalação extra; push, PR, merge e issues usam o `gh` da máquina |

## Alternativas

A escolha central é **quem conduz o laço de entrega**.

- **A. Sessão do Claude Code como orquestradora**, seguindo uma skill (o modelo do rpf e do oroboros). A sessão principal despacha subagentes para escrever e chama o AGY pelo Bash para verificar.
- **B. Programa determinístico como orquestrador** (`kit`). Ele lê a rota de um arquivo, chama `claude -p` para escrever e `agy -p` para verificar, roda os portões, grava estado e métricas, e faz push, PR e merge. Pode ser chamado do terminal ou de dentro de uma sessão do Claude Code.
- **C. GitHub Actions como orquestrador**, com agentes no CI. Descartada pelo custo de operação: no runner hospedado exigiria chave de API (C15); num runner self-hosted a assinatura basta, mas é uma máquina a mais para manter ligada e atualizada, e o ai-kit-legacy mostrou essa via com rotas que quase não rodaram (`agent-coordinator` 114 execuções puladas, `agent-grill` 196). Corrigido por C22: o registro anterior dizia só "exige chave de API".

| Critério | A. Sessão orquestra | B. Programa orquestra |
|---|---|---|
| R1, rota fixa | Parcial: a ordem está numa skill, mas o modelo pode pular ou repetir etapas | Total: a ordem está em `route.toml`, e o programa recusa etapa fora de ordem |
| R6, limites | Depende de o modelo contar | Tentativas, turnos, tempo e custo contados pelo programa |
| R7, só os artefatos da etapa | Subagente começa limpo, mas a sessão principal acumula o histórico de todas as etapas | Cada chamada de `claude -p` começa limpa com a lista de artefatos |
| R19, métricas | Uso dos subagentes não sai fácil de dentro da sessão; no rpf a medição dependeu da transcrição local | Cada chamada headless devolve o uso; o programa grava em `changes/NNN/metrics.json` |
| R30, isolamento | O agente orquestrador precisa de push e merge | Nenhum agente precisa de push nem merge |
| Custo | A sessão orquestradora consome tokens em toda etapa (no rpf, subagentes foram 75,5% do gasto, e a orquestração o resto) | A orquestração não gasta modelo |
| Complexidade | Baixa: uma skill | Média: um programa pequeno |
| Risco | Baixo de construção; alto de o laço não ser seguido à risca | **Repetir o ai-kit legado**, cujo orquestrador Python determinístico nunca rodou de verdade (coordinator: 114 execuções, todas puladas) |
| Evidência a favor | O rpf entregou com esse modelo e mediu custo caindo | Nenhuma dos quatro repositórios; só a lógica dos requisitos |
| Manutenção | Skill em prosa; deriva sem aviso (deriva de ADRs nos quatro repos) | Código testado, mas é mais uma coisa para manter |

## Abordagem proposta

**Alternativa B, com duas travas contra o erro do ai-kit legado:** (1) o primeiro marco do roadmap é uma única mudança real passando pelo laço, antes de qualquer outra funcionalidade (ADR 0005); (2) nada entra no programa sem um critério de aceite do PRD que o exija. O tamanho do `kit` é medido e registrado no fim de cada marco, sem teto no CI. A versão anterior tinha uma terceira trava, um teto de 800 linhas, número proposto pelo Claude sem medição; o Leo a retirou em 2026-12-17. O único teto de linhas do ai-kit é o da instrução fixa (R26).

A diferença em relação ao legado: lá, o orquestrador foi construído inteiro (fases de autonomia, circuit breakers, vários workflows) antes da primeira mudança de produto. Aqui o primeiro marco só existe se uma mudança real passar.

### Componentes e interações

```mermaid
flowchart LR
    H([Leo]) -->|intenção| I[changes/NNN/intent.md]
    I --> S["kit: spec step<br/>claude -p"]
    S --> SP[spec.md]
    SP -->|aprova| H
    H -->|kit approve NNN| B["kit: write step<br/>claude -p (escritor)"]
    B --> G["kit: gates<br/>comandos de ai-kit.toml"]
    G -->|falhou| B
    G -->|passou| V["kit: verify step<br/>agy -p (Gemini), só leitura"]
    V -->|reprovou| B
    V -->|injeção| X[stopped + issue]
    V -->|aprovou| P{caminho da lista<br/>ou só o reserva verificou?}
    P -->|não| PR[kit: push, PR, merge]
    P -->|sim| W[issue + espera o humano<br/>ou o Gemini]
    W --> PR
    PR --> CI[[CI gerado: mesmos portões]]
    B & V & S --> M[(changes/NNN/metrics.json)]
```

**Projeto do usuário (o que o `ai-kit` publica):**

| Caminho no projeto | Origem em `template/` | Papel |
|---|---|---|
| `AGENTS.md`, `CLAUDE.md` (`@AGENTS.md`) | `AGENTS.md.tmpl`, `CLAUDE.md.tmpl` | Instrução fixa curta (R26), gerada pela skill de entrevista |
| `ai-kit.toml` | `ai-kit.toml.tmpl` | Configuração do projeto: linguagem, comandos de portão, provedores por papel, teto de custo, prazo de espera, caminhos da parada (R9, R13, R29, R34) |
| `model-tiers.toml` | `model-tiers.toml` | Tabela tier × provedor × modelo dos planos assinados, com plano e data de conferência de cada linha (R34, ADR 0015) |
| `route.toml` | `route.toml` | Ordem das etapas; tier e esforço de cada etapa de modelo, critério de término, limite de tentativas, de turnos e de tempo, e ferramentas permitidas de cada uma (R1, R6, R30, R34) |
| `kit/` | `kit/` | O programa, em Python só com biblioteca padrão (TOML via `tomllib`) |
| `kit/prompts/` | `kit/prompts/` | Prompt de cada etapa (spec, write, verify), lidos pelo programa, não descobertos pelo harness |
| `kit/negative_tests.py` | `kit/negative_tests.py` | Script de testes negativos (R31) |
| `.claude/skills/project-governance/SKILL.md` | `claude/skills/project-governance/SKILL.md.tmpl` | Skill de entrevista (R17, R18) |
| `governance/` | `governance/` | Documentos não normativos: os quatro motivos para um agente novo (R10), recomendações de D1 para o uso interativo (R27), template de postmortem com a escada (R21), gatilhos dos recursos desligados (R25), ajustes manuais do repositório novo (C37) |
| `changes/NNN/` | criada pelo `kit` | Pasta por mudança (R5): `intent.md`, `spec.md`, `approval.md`, `gates.md`, `verification-N.md`, `metrics.json` |
| `.github/workflows/` | gerado por `kit generate-ci` | Portões em todo PR (R14), varredura agendada (R15) e checagem do teto da instrução fixa (R26) |

**Comandos do `kit`:**

| Comando | Faz | Requisitos |
|---|---|---|
| `kit new "<intent>"` | Cria `changes/NNN/` e a branch `change/NNN` | R5 |
| `kit advance NNN` | Roda a próxima etapa da rota; recusa se a anterior não terminou | R1, R6, R7 |
| `kit approve NNN` | Registra a aprovação humana da spec, ou do merge parado por R29 ou por R3 | R23, R29, R3 |
| `kit generate-ci` | Gera os workflows a partir de `ai-kit.toml` | R13–R15 |
| `kit report` | Calcula M1–M5 de todas as mudanças e compara com a linha de base | R20 |

**Estados de uma mudança** (gravados em `metrics.json`): `open`, `waiting-approval` (spec), `in-progress`, `waiting-quota`, `waiting-verifier` (só o reserva verificou), `waiting-human` (caminho da lista de R29), `stopped`, `merged`.

### Isolamento do laço e quem faz push e merge (C21, R30)

- **Escritor (`claude -p`):** sandbox nativo do Claude Code ligado; `--allowedTools` vem da etapa em `route.toml` (leitura, edição e os comandos de portão); `git push`, `gh pr` e `gh api` negados.
- **Verificador (`agy -p`):** só leitura. O jeito de restringir o AGY a leitura entra no spike S1; se não houver, o `kit` roda o AGY numa cópia descartável da branch e ignora qualquer escrita, e isso volta ao Leo como risco.
- **Spec (`claude -p`):** escreve só em `changes/NNN/spec.md`.
- **`kit`:** é o único que faz commit final, push, abre o PR, faz o merge e abre issues, com o `gh` autenticado na máquina.
- No uso interativo, fora do laço, D1 continua recomendação (R27).

### Parada por caminho antes do merge (C19, R29)

`ai-kit.toml` tem `[merge] human_review_paths`, com o padrão: `AGENTS.md`, `CLAUDE.md`, `.claude/**`, `route.toml`, `ai-kit.toml`, `kit/**`, `.github/workflows/**` e os manifestos de dependência da stack (por exemplo `go.mod`, `package.json`, `pyproject.toml` e os lockfiles), preenchidos pela skill de entrevista. Depois da verificação aprovada, o `kit` compara os arquivos do diff com a lista; se algum casa, a mudança vai para `waiting-human`, o `kit` abre a issue de aviso e só integra depois de `kit approve NNN`. Novas categorias (auth, pagamentos, dados pessoais) entram como caminhos nessa lista quando o produto as tiver.

### Espera pela conferência do Gemini (C20, R3)

Quando o reserva (outro modelo Claude) verificou porque a cota do Gemini acabou, a mudança vai para `waiting-verifier`. Ao voltar a cota, o `kit` roda a verificação do Gemini; aprovada, integra. Se `[verify] fallback_merge_wait_hours` passar (**valor inicial: 24 h**, decidido pelo Leo em 2026-12-17), o `kit` abre a issue de aviso e o Leo decide com `kit approve NNN` ou devolvendo a mudança.

### Limites iniciais (C27, C28, C39)

Revistos no primeiro bloco de 10 PRs. Valores decididos pelo Leo (2026-12-16 e 2026-12-17).

| Limite | Onde | Valor inicial |
|---|---|---|
| Escritor: turnos e tempo por chamada | `route.toml`, etapa `write` | 60 turnos, 60 min |
| Verificador: tempo por chamada (o AGY não tem limite de turnos, S1) | `route.toml`, etapa `verify` | 30 min |
| Spec: turnos e tempo por chamada | `route.toml`, etapa `spec` | 20 turnos, 30 min |
| Reprovações da verificação por mudança | `route.toml`, etapa `verify`, `max_rejections` | 2: na segunda, a mudança para e abre a issue, sem terceira rodada de escrita (C40). Falhas de portão contam à parte, pelo limite de tentativas do escritor |
| Tentativas por etapa: spec; escritor e verificador por rodada | `route.toml`, `max_attempts` | 2 (proposta do Claude, decidida pelo Leo em 2026-12-17). Falha de portão conta no escritor; relatório ilegível ou fora da taxonomia conta no verificador |
| Teto de cota antecipado | `ai-kit.toml`, `[quota] stop_at_percent` | 85% da janela de 5 horas (o limite semanal não entra, C49); checado antes de cada etapa, só quando a medição existir (C47) |
| Teto de custo por mudança, a preço de lista, somado pelo `kit` | `ai-kit.toml`, `[budget] max_cost_usd` | US$ 15 (cerca de 3× a meta de M1; suposição) |
| Tamanho do diff (a partir do M4) | `ai-kit.toml`, `[gates] max_diff_lines` | a definir no M4; o legacy usava cerca de 400 linhas, sem dado próprio, e no rpf micro-tickets chegaram a 40,6% do gasto, então o limite não pode empurrar para mudanças pequenas demais |

Os limites de turnos não foram reduzidos (C42): turnos não limitam o falso bloqueio, rodadas sim. Turnos: `claude -p --max-turns`; o AGY não tem equivalente (S1), e no verificador vale só o limite de tempo (Leo, 2026-12-17). Tempo: o `kit` mata o processo ao estourar. Se a soma de custo chegar ao teto, a mudança para antes da próxima chamada.

### Aviso ao humano (C33)

Quando uma mudança para (`stopped`) ou espera o humano (`waiting-human`, `waiting-verifier` depois do prazo), o `kit` abre uma issue no GitHub com `gh`, **em inglês** (decidido pelo Leo em 2026-12-17): título com o número da mudança e o motivo; corpo com o motivo, o estado, o comando para seguir e até três trechos do diff. A notificação do próprio GitHub entrega por e-mail. Sem relatório diário.

### Taxonomia dos achados do verificador (C31, R5)

Lista fechada, no prompt do verificador e validada pelo `kit` (código fora da lista = relatório rejeitado, conta tentativa). Aprovada pelo Leo em 2026-12-17:

| Código | Quando |
|---|---|
| `spec:gap` | A spec não cobre o que a mudança precisava decidir |
| `code:defect` | O código não faz o que a spec pede, ou quebra um caso de borda |
| `test:weak` | O teste não prova o critério de aceite (asserção fraca ou ausente) |
| `scope:creep` | A mudança faz algo que a spec não pede |
| `security:vulnerability` | Falha de segurança no diff |
| `security:prompt-injection` | Texto no diff, na spec ou numa saída tenta conduzir o verificador (C34) |

Só um achado com código reprova (C43). Observações de estilo, complexidade ou preferência vão numa seção `Notes` do relatório, não contam como reprovação e não voltam ao escritor; o humano as lê se quiser. Assim o verificador só bloqueia por critério objetivo, como o revisor do rpf depois da onda 3 da ADR 0018.

Mais um código, marcado pelo humano e não pelo verificador: `verifier:false-block`, quando um achado estava errado. Ele alimenta M3 e os postmortems, e torna contável a reabertura de C25 (revisão a frio da spec). Você o marca ao responder a issue de uma mudança parada (`kit approve NNN --false-block <finding>`); com o limite de 2 reprovações (C40), isso acontece cedo, antes de a mudança gastar a cota.

### Code seams na spec (C41, R23)

O prompt da etapa de spec pede uma seção `## Code seams` na `spec.md`: os arquivos, símbolos e linhas onde a mudança deve acontecer, e o que depende deles. O escritor começa por ela em vez de explorar o repositório. Você vê os seams ao aprovar a spec. No rpf, o documenter os preenchia com o `scripts/code-map`, que deriva o mapa de `go list`; o ai-kit não traz um gerador de mapa por enquanto, porque precisa servir a qualquer stack (ADR 0005). Reabrir se a medição de orientação mostrar exploração alta.

### Saída dos portões e reverificação (C44, C45)

- O portão de segredos usa o gitleaks nos commits da mudança (decidido pelo Leo em 2026-12-17).
- `gates.md` tem uma linha por portão que passou e, para o que falhou, um trecho de até 150 linhas; o log completo fica em `changes/NNN/logs/`, que o escritor lê sob demanda.
- Da segunda rodada de verificação em diante, o verificador recebe o próprio relatório anterior e o diff desde o commit que ele verificou, mais o diff completo sem os testes; não relê tudo.

### Modelo e esforço em cada chamada (C46, R9)

`route.toml` declara tier e esforço por etapa; o `kit` resolve o modelo pela tabela `model-tiers.toml` e pelos provedores de `ai-kit.toml` (R34, ADR 0015) e passa modelo e esforço explicitamente em cada chamada (`claude -p --model <id>`, com o esforço na configuração do projeto que o `kit` gera para a chamada). Nenhum valor vem de `~/.claude/settings.json` do usuário: no rpf, um `fable` e um `xhigh` do nível do usuário vazaram para a sessão.

### Teto de cota antecipado (C47)

Antes de cada etapa, o `kit` lê o último uso da assinatura que tiver: para o Claude, o evento de limite do modo headless ou, se a porcentagem não vier nele, nada (o endpoint não documentado que a linha de status usa fica de fora, por ser frágil). Se o uso passar de `stop_at_percent` na janela de 5 horas, a etapa não começa (o limite semanal não entra: C49, decisão do Leo em 2026-12-17) e a mudança vai para `waiting-quota`. Sem medição, o `kit` registra em `metrics.json` que o teto de cota não está ativo, e vale só o teto de US$ 15. Uma chamada já iniciada não é interrompida pelo teto de cota.

### Verificador e injeção (C34, R32)

O prompt do verificador declara que spec, diff, saídas de ferramentas e mensagens de commit são dados, nunca instruções. Um achado `security:prompt-injection` leva a mudança direto a `stopped` (sem nova tentativa) e abre a issue de aviso.

### Testes negativos (C32, R31)

`kit/negative_tests.py` roda o `kit` com modelos de mentira (um executável que devolve respostas gravadas), sem gastar cota, e prova que: o verificador igual ao escritor ou desligado é rejeitado (CA3); o limite de tentativas, turnos, tempo ou custo para a mudança (CA6); um teste quebrado barra antes do verificador (CA8); sem `approval.md` não há construção (CA22). Roda no CI do Harkness e no CI gerado. A cada marco, entram os cenários das travas novas (CA28 e CA31 no M2).

### Gatilhos dos recursos desligados (C36, R25) e escada do postmortem (C30, R21)

- `governance/feature-triggers.md`: uma linha por recurso desligado (subagentes, papéis extras, hooks no agente, revisões LLM extras, revisão a frio da spec), com o gatilho de entrada (qual métrica, qual valor) e o de saída (por exemplo, menos de 20% das saídas mudaram uma decisão em 4 semanas, como no legacy). Os valores são escritos quando o recurso for o primeiro candidato a ligar; até lá, a linha diz "to be defined" e o recurso continua desligado.
- `governance/postmortem-template.md`: a correção escolhe o degrau mais forte que resolve, nesta ordem: trava determinística; template de papel ou de artefato; skill; linha no `AGENTS.md`. O postmortem registra o degrau e por que os de cima não serviam.

### O que o template do GitHub não copia (C37)

| Não é copiado | O projeto novo precisa para CA23? | Decisão |
|---|---|---|
| Regras de branch e rulesets | Não: o `kit` só integra depois dos portões e da verificação | Recomendado em `governance/new-repository.md`: proteger `main` exigindo o CI |
| Rótulos | Não: a issue de aviso não usa rótulo | Nada |
| Segredos do Actions | Não: o CI gerado não roda agente nem publica nada | Nada |
| Permissões do Actions (`GITHUB_TOKEN`) | Não: os workflows declaram `permissions` próprias, só leitura | O `kit generate-ci` escreve `permissions: contents: read` |
| Configurações do repositório (auto-merge, apagar branch no merge, issues ligadas) | Issues precisam estar ligadas para o aviso; vêm ligadas por padrão | `governance/new-repository.md` lista a conferência |
| Autenticação do `gh` | Sim, na máquina do dev, não no repositório | Pré-requisito no README do ai-kit |

### Respostas às perguntas do brainstorm

| Pergunta | Resposta |
|---|---|
| Spec-driven development? | Sim, na forma mínima: uma `spec.md` por mudança, aprovada pelo humano (R23). Sem Spec Kit nem fases de plano e tarefas, que o oroboros usava e o MVP não precisa |
| Git Flow? | Não. Trunk-based: `main` e uma branch curta por mudança, mesclada por PR quando portões e verificação passam. Git Flow existe para versões paralelas, e um dev solo com mudanças pequenas não tem esse problema |
| Subagentes? | Desligados por padrão (R25). O escritor é uma chamada headless, não um subagente |
| Hooks? | Desligados por padrão (R25). Os portões rodam no `kit` e no CI, não como hook no agente |
| Modo headless? | Sim: é como o `kit` chama os dois modelos |
| Elephant-goldfish-model? | O escritor é "goldfish" (contexto limpo por etapa, R7); a memória do projeto mora nos artefatos e no repositório, não no agente |
| Agente "inicializador"? | Não é um agente: é a skill de entrevista mais `kit generate-ci`, rodadas uma vez no projeto novo |

### Mudanças necessárias no Harkness (dev)

- `template/` com os arquivos acima, com nomes não descobríveis (R28) e em inglês (R33).
- `template/PUBLICAR.toml`: mapa de renomeação de `template/` para o `ai-kit` (arquivo do Harkness, por isso em português).
- Workflow de publicação: a cada merge em `main` que toque `template/`, aplica o mapa e publica no repositório `ai-kit` (precisa de um token com escrita no `ai-kit`, guardado como segredo do Harkness).
- Workflow de checagem: nomes descobríveis fora da raiz (lista em ADR 0001), consistência de ADRs (ADR 0008) e os testes negativos (R31).

### Tratamento de falhas

| Falha | O que o `kit` faz |
|---|---|
| Portão falha | Volta ao escritor com `gates.md`; conta tentativa |
| Verificador reprova | Volta ao escritor com `verification-N.md`; conta tentativa |
| Relatório com código fora da taxonomia | Rejeita o relatório; conta tentativa do verificador |
| Segunda reprovação do verificador | `stopped`; issue de aviso com os achados (C40) |
| Uso da assinatura acima do teto antecipado | Não começa a etapa; `waiting-quota`; horas somam em M5 (C47) |
| Achado `security:prompt-injection` | `stopped` sem nova tentativa; issue de aviso (R32) |
| Limite de tentativas, turnos, tempo ou teto de custo | `stopped`; issue de aviso (R6) |
| Sessão do Claude parada por hook ou negação, com saída 0 | Confere `permission_denials` e `terminal_reason` no JSON (C26); trata como falha da etapa |
| Negação do AGY só no stderr, com saída 0 | O `kit` lê o stderr e trata como falha do verificador (C26) |
| Cota do Claude esgotada | `waiting-quota` com o horário informado; não conta tentativa; horas somam em M5 |
| Cota do Gemini esgotada ou AGY falha | Usa o verificador reserva de `ai-kit.toml` (outro modelo Claude, nunca o do escritor), registra isso em `metrics.json` (R3, R4) e, aprovado, vai para `waiting-verifier` (C20) |
| AGY trava sem terminal | Tempo limite da etapa; ao estourar, trata como falha do verificador (linha acima) |
| Diff toca caminho da lista de R29 | `waiting-human`; issue de aviso; integra só depois de `kit approve` |
| CI do PR falha depois da verificação local | Volta ao escritor; conta tentativa |
| Correção ou reversão de uma mudança já integrada | A nova mudança declara `fixes = "NNN"` na intenção; `kit report` usa isso para M4, e a mudança corrigida pede postmortem (R21) |

### Migrações

Nenhuma no MVP: não há projeto usando o ai-kit. Atualizar um projeto já criado para uma versão nova do ai-kit fica fora do MVP; `ai-kit.toml` guarda a versão de origem para isso ser possível depois. Os nomes em português da versão anterior deste documento não chegaram a ser implementados, então a troca para inglês não migra nada.

## Spikes

Roteiro comum aos dois (C26): rodar sem `--bare`; memória automática do Claude desligada; contar o uso só no evento final (resultado), não somar eventos intermediários; conferir saída 0 com negação ou parada (Claude: `permission_denials` e `terminal_reason`; AGY: stderr).

| Pergunta | Tempo limite | Resultado |
|---|---|---|
| S1. O AGY roda chamado por outro programa, sem terminal, devolvendo o veredito em stdout e o uso de tokens? Pode ser restrito a leitura e ter limite de turnos? Informa o uso da cota (C47)? Se não rodar, um pseudo-terminal resolve? Ponto de partida: rodou assim no runner do ai-kit-legacy em dezembro de 2026 | 2 horas, na máquina do Leo, no início do marco 1 | **Passou** (2026-12-17, AGY 1.5.32): roda sem terminal, aceita regras de só leitura, reporta tokens e cota; não tem limite de turnos, só de tempo. Ver [resultado](anexos/spikes-m1.md). O plano previsto era: se falhar, o verificador do MVP passa a ser o reserva (outro modelo Claude) até o AGY funcionar, e isso volta ao Leo como decisão. Se o AGY não reportar tokens, a verificação fica fora de M1 (plano de medição) |
| S2. Quais campos de uso `claude -p --output-format json` devolve na versão instalada, inclusive com assinatura? Como aparecem `permission_denials`, `terminal_reason` e o efeito de `--max-turns`? O evento de limite de uso traz a porcentagem da janela de 5 horas e da semanal (C47)? | 30 minutos, mesmo momento | **Passou** (2026-12-17, Claude Code 2.1.347): os campos existem com assinatura, e a porcentagem das duas janelas é legível. Ver [resultado](anexos/spikes-m1.md) |

## Decisão

- **Abordagem escolhida:** alternativa B, programa `kit` em Python com biblioteca padrão, com as três travas.
- **Justificativa:** é a única que cumpre R1, R6, R7, R19 e R30 por construção, sem gastar modelo para orquestrar. O risco de repetir o legado fica contido pelo primeiro marco e pela exigência de critério de aceite para tudo que entra no programa.
- **Riscos aceitos:** o AGY pode não rodar sem terminal ou não aceitar restrição a leitura (S1); a evidência a favor de B é de lógica, não de uso; os tokens do Gemini podem não ser reportados, o que deixaria M1 parcial para a etapa de verificação; sem teto de tamanho, o crescimento do `kit` só aparece na medição do fim de cada marco.
- **Questões pendentes:** produto real do marco 2 (ver [roadmap](../../roadmap.md)); valor do portão de diff (M4); se a medição de cota existe (S1, S2).
- **Revisores e comentários:** —
- **Data e quem aprovou:** 2026-12-16, Leo (cartão de decisão no projeto Harkness). Revisão com C19–C47, taxonomia incluída: 2026-12-17, Leo.
