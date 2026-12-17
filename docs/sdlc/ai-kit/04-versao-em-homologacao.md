# Versão em homologação · ai-kit

> Fase 4 do dossiê. Esta versão cobre o **M2** do [roadmap](../../roadmap.md): o `kit` mínimo, construído no Harkness e instalado à mão no `lbcosta/imagin3d` (C48). **Plano aprovado pelo Leo em 2026-12-17 (merge do PR 7).**

## Premissas do plano

- O código do `kit` nasce já em `template/` (`template/kit/`, `template/route.toml`, `template/ai-kit.toml`), em inglês (R33), para o M3 só acrescentar a publicação, sem mover arquivos. Nenhum nome descobrível entra em `template/` no M2.
- Python só com biblioteca padrão, compatível com o 3.12 do Ubuntu do Leo (testado aqui com `python3.12`). Testes com `unittest`.
- Os testes do `kit` e os testes negativos usam modelos de mentira: um executável que devolve respostas gravadas no formato observado nos spikes ([resultado](anexos/spikes-m1.md)). Nada gasta cota até a fatia 6.
- Cada fatia é um PR para `main` do Harkness. Ao fim de cada uma, o Leo revisa e decide o merge; a fatia seguinte só começa depois.
- Nada entra no `kit` sem um critério de aceite listado na fatia (ADR 0005). O tamanho do `kit` é registrado no fim do M2 (ADR 0013).

## Divisão do trabalho

| Fatia | Mudança | Critérios de aceite cobertos | PR | Status |
|---|---|---|---|---|
| 1 | **Esqueleto e configuração.** Pacote `kit`; leitura e validação de `route.toml` (ordem das etapas, limites, ferramentas, modelo e esforço por etapa) e `ai-kit.toml`; rejeição de verificador igual ao escritor, de reserva igual ao escritor e de verificação ausente; `kit new` cria `changes/NNN/` com `intent.md` e `metrics.json` e a branch `change/NNN`; modelo de mentira; início de `negative_tests.py` (cenários de configuração de CA3); workflow do Harkness que roda os testes do `kit` e os negativos em cada PR | CA1, CA3 (configuração), CA5 (pasta), CA9 (declaração), CA30 (início) | [8](https://github.com/lbcosta/harkness/pull/8) | Mesclado; revisão do Leo na volta |
| 2 | **Spec e aprovação.** Adaptador do `claude -p` (modelo e esforço explícitos, `--max-turns`, tempo limite com morte do processo, `--allowedTools` da etapa, configuração do usuário ignorada, leitura de `permission_denials` e `terminal_reason`, custo e uso); prompt da spec com `## Code seams`, conferido pelo `kit`; `kit advance` recusa etapa fora de ordem; `kit approve NNN` grava `approval.md`; sem ela, não há escrita; cada chamada recebe só os artefatos da etapa | CA1, CA4 (escritor), CA7, CA9 (passagem), CA22; negativo de CA22 | [9](https://github.com/lbcosta/harkness/pull/9) | Mesclado; revisão do Leo na volta |
| 3 | **Escritor e portões.** Etapa `write`; o `kit` faz os commits do escritor (um só agente por mudança); portões de `ai-kit.toml` com `gates.md` enxuto e logs em `changes/NNN/logs/`; volta ao escritor quando um portão falha; limites de tentativas, turnos e tempo; teto de custo somado antes de cada chamada | CA2, CA6 (escritor e custo), CA8, CA8c; negativos de CA6 e CA8 | [10](https://github.com/lbcosta/harkness/pull/10) | Mesclado; revisão do Leo na volta |
| 4 | **Verificador.** Adaptador do `agy -p` com as regras de negação e `stream-json` (negação por passo com `state: ERROR`), só limite de tempo; prompt com a taxonomia, notas e "dados, não instruções"; validação dos códigos; 2 reprovações no máximo; `security:prompt-injection` para a mudança; reverificação incremental; reserva Claude quando a cota do Gemini acaba, com `waiting-verifier` e prazo de 24 h | CA3 (execução), CA3b, CA4 (verificador), CA5b, CA6 (reprovações), CA31; negativos de CA3 e CA31 | [11](https://github.com/lbcosta/harkness/pull/11) | Mesclado; revisão do Leo na volta |
| 5 | **Integração e avisos.** Parada por caminho (`human_review_paths`, `waiting-human`); push, PR e merge feitos pelo `kit` com o `gh`; issue de aviso em inglês com até três trechos do diff; teto de cota antes de cada etapa (`agy usage --json` e `claude -p "/usage"`), `waiting-quota` e horas de M5; `metrics.json` completo (M1, M3, M5, `fixes` para M4) | CA6b, CA6c, CA16 (parte local), CA28, CA29; negativo de CA28 | [13](https://github.com/lbcosta/harkness/pull/13) | Mesclado; revisão do Leo na volta |
| 6 | **Instalação no imagin3d e ensaio na máquina do Leo.** PR manual no imagin3d com `kit/`, `route.toml` e `ai-kit.toml` (portões do CMake e do `ctest`); uma chamada barata de cada adaptador com os CLIs reais; primeira vez do sandbox do Claude Code no WSL | CA29 (sandbox ligado de verdade) | [imagin3d 2](https://github.com/lbcosta/imagin3d/pull/2) | Mesclado em 2026-12-17, depois de três ensaios: os dois primeiros acharam cinco defeitos no `kit`; o terceiro rodou o laço inteiro numa cópia descartável e passou |
| 7 | **A câmera pelo laço.** O Leo escreve a intenção, aprova a spec, e o laço segue até o merge no imagin3d. Registro do tamanho do `kit`, das métricas e fechamento do M2 no painel e no roadmap | Critério de saída do M2 | [imagin3d 4](https://github.com/lbcosta/imagin3d/pull/4) | Mesclado pelo `kit` em 2026-12-17, com a aprovação do Leo |

Conferência nos dois sentidos, contra a linha do M2 no roadmap (R1–R8, R19, R23, R29–R32): todo critério de aceite desses requisitos tem fatia. CA16 fica parcial no M2 porque a coleta no CI (R16) é do M3. CA8b é do M4.

## Questões em aberto antes de cada fatia

| Questão | Bloqueia | Situação |
|---|---|---|
| Portão de segredos (R8) no imagin3d: que ferramenta usar | — | **Decidido pelo Leo em 2026-12-17: gitleaks**, nos commits da mudança (`gitleaks git --log-opts=main..HEAD`). Entra no `ai-kit.toml` do template; no imagin3d, junto com a atualização do `kit/` depois do merge da câmera |
| Modelo e esforço de cada etapa (spec, escritor, verificador, reserva) | Fatia 6 | Vêm da thread "Escolher modelo e esforço por etapa do kit": spec `claude-opus-5-5`/medium, escritor `claude-sonnet-5-5`/medium, verificador `agy` `gemini-4-neon`/medium, reserva `claude-opus-5-5`/medium. Entram no `route.toml` do imagin3d na fatia 6 |
| Limite de tentativas da spec e do escritor (`max_attempts`): nenhum documento tem esse valor | Fatia 6 | **Decidido pelo Leo em 2026-12-17: 2** (proposta do Claude), igual ao limite de reprovações |
| Flag `--effort` e chave do sandbox (`sandbox.enabled` no `--settings`) do `claude -p` | — | **Resolvido no ensaio (Claude Code 2.1.347):** as duas são aceitas. Com o Bash liberado num teste à parte, o comando escreveu na pasta de trabalho e o sandbox bloqueou a rede. A escrita fora da pasta foi barrada antes, pela permissão, então o sandbox não foi testado nesse ponto |
| Como o `claude -p` informa que a cota acabou no meio de uma chamada (os spikes não viram) | Fatia 6 | Até lá, tratado como falha da etapa |
| Preço de lista do `gemini-4-neon`, para somar o teto e M1 (o AGY não informa dólar) | Fatia 6 | Não achado em 2026-12-17 (a busca só trouxe o Gemini 4 Argon, por fontes secundárias). O `ai-kit.toml` aceita `[prices."<modelo>"]`; sem preço, a chamada fica marcada `cost_unknown` e fora do teto e de M1, como lacuna |
| Limite de tentativas do verificador por rodada (`max_attempts` da etapa `verify`): relatório ilegível, fora da taxonomia ou chamada que falha | Fatia 6 | **Decidido pelo Leo em 2026-12-17: 2** (proposta do Claude) |
| Formato de `agy usage --json` e do `stream-json` do AGY | — | **Resolvido no ensaio (AGY 1.5.32):** resultado em `{"event":"result","result":{...}}`, passos em `{"event":"step_update","step_update":{...}}`, cota em `command.data.groups[].buckets[]` com `id` e `window` (`5h`). O `kit` lê só o `id` e a `window` do bucket |
| Quais arquivos do imagin3d contam como manifesto de dependência em `human_review_paths` (`CMakeLists.txt`?) | Fatia 6 | A decidir com o Leo |

## Autorizações do Leo durante o M2

- 2026-12-17: merge das fatias 1 a 5 sem esperar a revisão dele; ele revisa tudo na volta. Código em `template/kit/`. O `kit` faz o merge sozinho no imagin3d (ADR 0006). O `CMakeLists.txt` conta como manifesto de dependências do imagin3d.
- 2026-12-17: **desvio do M2:** o Leo delegou ao Claude o `kit approve` da spec da câmera. Pela ADR 0006 e por R23, essa aprovação é humana; o registro da aprovação vai dizer quem aprovou, e a spec aprovada fica anotada aqui para a revisão dele.

## Desvios do design técnico

| Fatia | Desvio | Motivo |
|---|---|---|
| 1 | O verificador reserva fica em `route.toml` (`fallback_agent`, `fallback_model`, `fallback_effort` na etapa `verify`), não em `ai-kit.toml` | O design dizia as duas coisas: modelo e esforço por etapa em `route.toml` (C46) e o reserva em `ai-kit.toml`. Num só arquivo, a regra "reserva nunca usa o modelo do escritor" é checada num lugar só |
| 1 | O modelo falso entra na fatia 2, não na 1 | A fatia 1 não chama modelo nenhum; os cenários de CA3 dela só precisam da configuração (ADR 0005) |
| 7 | O `kit new` já faz push da branch da mudança, e o `kit` a envia de novo ao fim de cada comando e antes de abrir uma issue de aviso; com o GitHub recusando o push por e-mail privado (GH007), o `kit new` desfaz a mudança e explica como usar o e-mail `noreply`, sem mexer na configuração do git do usuário | Achados da câmera: a issue de parada apontava para uma branch que não estava no GitHub, e a recusa do push só apareceu na integração, depois de gastar a cota |
| 6 | O escritor e a spec só enxergam as ferramentas da etapa (`--tools`, com os nomes tirados de `allowed_tools`) | No ensaio, o Bash aparecia para o escritor e era negado; uma negação queima a tentativa |
| 6 | O portão de testes do imagin3d usa `ctest --no-tests=error` | Sem isso, um projeto sem testes passaria no portão |
| 5 | O `kit` lê `route.toml` e `ai-kit.toml` da branch base, só roda a partir dela e sempre volta para ela | Sem isso, um escritor que edita a configuração ou o próprio `kit/` na branch da mudança mudaria as regras da própria execução antes da parada por caminho (R29) |
| 5 | Teto de cota do Claude: lê a janela de 5 horas do `rate_limit_event` que as chamadas do `claude -p` trazem (agora em `stream-json`) e guarda a última leitura em `.git/kit-quota.json`; não interpreta o texto do `/usage` | O evento é estruturado (spike S2); o `/usage` é texto em inglês sem formato garantido. Sem leitura, o teto fica inativo e isso é registrado (CA6c) |
| 5 | Gemini acima do teto conta como indisponível: o reserva verifica e o merge espera o Gemini (`waiting-verifier`) | O design não dizia o que fazer com o teto do Gemini; mandar a mudança para `waiting-quota` desperdiçaria o reserva que R3 prevê para esse caso |
| 5 | O `kit` não espera o CI do PR antes do merge | O imagin3d não tem CI, e o CI gerado (`kit generate-ci`) é do M3 |
| 5 | O estado `merged` e o resumo (custo, rodadas, modelos, horas de cota, `fixes`) são gravados antes do push; se o merge falhar, a mudança vai a `stopped` por cima | Assim o commit mesclado já carrega o registro final, sem commit direto na `main` |
| 4 | O verificador responde com um bloco JSON (achados com código, arquivo, linha, resumo e evidência; notas); o `kit` grava `verification-N.md` a partir dele | O verificador não escreve arquivo (R30), então o relatório vem pela saída |
| 4 | O reserva (Claude) tem `fallback_max_turns = 30` | O reserva é um modelo Claude, que tem turnos; 30 é o limite do verificador decidido pelo Leo em C27, antes de o AGY mostrar que não tem turnos |
| 4 | A reverificação recebe o relatório anterior, o diff desde o commit verificado e o diff completo **com** os testes | Separar testes depende da stack, e o verificador precisa dos testes para `test:weak` |
| 4 | Falhas de portão contam no limite do escritor **por rodada**; cada reprovação abre uma rodada nova | Sem isso, uma falha de portão e uma reprovação esgotariam as 2 tentativas do escritor antes do limite de 2 reprovações (C40) |
| 4 | `kit approve NNN --false-block V2-F1` marca o achado; não muda o estado da mudança | O design só dizia como marcar |
| 3 | O esforço vai pela flag `--effort` do `claude -p`, não por uma configuração gerada | Mais simples; sugerido pela thread de modelos (Claude Code 2.1.351). Uma flag errada falha alto, uma chave errada seria ignorada em silêncio |
| 3 | Na etapa `verify` com `agent = "agy"`, o modelo precisa começar com `gemini-`; a comparação com o modelo do escritor ignora o sufixo de esforço | O AGY também serve modelos Claude, e o agente sozinho não prova que o verificador é Gemini (ADR 0002) |
| 3 | Uma tentativa do escritor que falha é descartada inteira, e a seguinte começa limpa; uma tentativa que não muda nenhum arquivo conta como falha | Estado determinístico entre tentativas |
| 3 | Os portões param no primeiro que falha; os logs completos são commitados em `changes/NNN/logs/` | Os seguintes costumam depender dele; o log no repositório fica junto dos outros registros da mudança. Risco: logs grandes no histórico |
| 2 | A aprovação grava o hash da spec em `approval.md`; uma spec editada depois da aprovação não é construída | O design só pedia `approval.md`; sem o hash, editar a spec depois de aprovada passaria pela trava de CA22 |
| 2 | A etapa de spec que altera outro arquivo além da spec para a mudança e descarta a alteração | R30: a spec escreve só em `spec.md`; o `--allowedTools` restringe, e o `kit` confere |
| 1 | `approve`, `gates` e `integrate` são etapas declaradas em `route.toml`, ao lado de `spec`, `write` e `verify` | Assim a ordem inteira está no arquivo (CA1), e o `kit` recusa uma rota que ponha a escrita antes da aprovação, o verificador antes dos portões ou que tire o verificador |

## Fatia 7: a câmera pelo laço (mudança 001 do imagin3d)

Registro de 2026-12-17. Os dados vêm de `changes/001/metrics.json`, no `main` do imagin3d.

| Etapa | Modelo | Tentativas | Resultado | Duração | Custo a preço de lista |
|---|---|---|---|---|---|
| Spec | `claude-opus-5-5`/medium | 1 | aceita | 77 s | US$ 0,41 |
| Escritor | `claude-sonnet-5-5`/medium | 1 | aceito | 43 s | US$ 0,16 |
| Portões | — | 1 rodada | build e `ctest` passaram | — | — |
| Verificador | `gemini-4-neon`/medium | 1 | aprovado, sem achados, 1 nota de estilo | 50 s | desconhecido (`cost_unknown`) |

- **Tempo:** 3 min 26 s de `kit new` até `waiting-human`, com a aprovação da spec no meio; 34 min de espera pelo Leo; merge em menos de 10 s depois da aprovação. Total de 37 min.
- **Intenção e aprovação da spec:** a intenção foi redigida pelo Claude a partir dos 6 critérios combinados com o Leo, e não escrita por ele, como o plano previa. A spec foi aprovada pelo Claude, por delegação; `approval.md` diz isso (sha256 `7fbb463b…`). As duas coisas são desvios do M2, para a revisão do Leo.
- **O que a spec acrescentou aos 6 critérios:** erro também quando Eye é igual a At e quando Up é zero, e um caso de Up quase paralelo que não pode dar erro.
- **Conferido fora do laço:** os critérios 8 e 10 da spec (câmera sem raylib; o renderizador sem as constantes antigas) não são cobertos pelos portões. Rodados à mão, passaram.
- **Teto de cota:** inativo na etapa da spec, por falta de leitura anterior, e ativo nas seguintes (CA6c).
- **Tamanho do `kit` (ADR 0013), como instalado:** 2.055 linhas de Python, das quais 402 são de `negative_tests.py` e 65 de `fake_model.py`.

- **Merge:** o Leo aprovou no chat do projeto, e o Claude registrou em `merge-approval-1.md`. O `kit` fez o push, o PR e o merge. Depois do merge, o `main` compila e o `ctest` passa.
- **Hashes refeitos:** por causa da troca de e-mail, o commit citado em `metrics.json` como verificado (`8ea3c6b`) corresponde a `b595b7a` no `main`. A branch original está só no clone do Leo, em `backup/change-001-original`.

### Critério de saída do M2

| Critério do roadmap | Evidência |
|---|---|
| Uma mudança real da intenção ao merge | [PR 4 do imagin3d](https://github.com/lbcosta/imagin3d/pull/4) |
| Spec aprovada | `approval.md`; aprovada pelo Claude, por delegação do Leo (desvio) |
| Verificação pelo Gemini | `verification-1.md`, `gemini-4-neon`, sem achados |
| Métricas gravadas | `changes/001/metrics.json`; custo do Gemini desconhecido |
| Testes negativos passam | 19 de 19 no imagin3d, no terceiro ensaio |
| Tamanho do `kit` registrado | 2.055 linhas, acima |

Continuam em aberto: o portão de segredos, os limites `max_attempts` propostos pelo Claude e o preço do `gemini-4-neon`.

### Achados para o `kit`

| Achado | Efeito | Situação |
|---|---|---|
| O `kit` só faz push na integração, mas a issue de `waiting-human` aponta para a branch `change/NNN` | O revisor não encontra a branch no GitHub; vê só três trechos do diff na issue | Corrigido no template pelo [PR 17](https://github.com/lbcosta/harkness/pull/17): push desde o `kit new` e antes de cada issue de aviso. No imagin3d, entra na atualização do `kit/` depois da câmera |
| O GitHub recusou o push de `change/001` por causa da proteção de e-mail da conta: os commits locais usam um e-mail privado | Sem correção, o push da integração falha e a mudança vai a `stopped` | Contornado no clone do Leo, com o OK dele: e-mail `noreply` na configuração local e os 8 commits refeitos, com conteúdo, mensagens e datas iguais. Desde o [PR 17](https://github.com/lbcosta/harkness/pull/17), o `kit new` faz push na hora, então a recusa aparece antes de qualquer chamada de modelo, com a instrução do e-mail `noreply` |

## Resultados da CI
| Versão / commit | Compilação | Análises | Testes | Link |
|---|---|---|---|---|

## Versão
- **Identificador:** —
- **Ambiente de homologação:** o `lbcosta/imagin3d` na máquina do Leo (WSL Ubuntu)
- **Data:** —
- **Corrige:** —
- **Migrações:** nenhuma
- **Falhas conhecidas na CI:** —
