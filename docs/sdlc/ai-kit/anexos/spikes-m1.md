# Resultado dos spikes do M1 (S1 e S2)

> Rodados em 2026-12-17 na máquina do Leo, com assinaturas, sem chave de API. Roteiro: [design técnico, seção Spikes](../03-decisao-tecnica.md#spikes) (C26). Os fatos abaixo foram observados nas versões indicadas; as consequências são **propostas**, ainda sem decisão do Leo, salvo onde indicado.

**Resumo:** S1 passou. O AGY roda sem terminal, aceita restrição de escrita e de comandos, reporta tokens e informa a cota; só não tem limite de turnos. S2 passou. O Claude Code reporta uso, negações, motivo de parada e a porcentagem das duas janelas de cota. O teto antecipado (C47) **tem medição** nos dois fornecedores.

## Como foi testado

- Um programa Python no WSL (Ubuntu) chamou os dois CLIs com stdin nulo, stdout e stderr em pipes e sessão própria, ou seja, sem terminal.
- AGY 1.5.32, instalado no Windows e chamado do WSL como `agy.exe`, modelo `gemini-4-hydrogen-low`. Claude Code 2.1.347 no WSL, modelo `haiku`. Modelos baratos, para poupar cota.
- Projeto de brinquedo: uma spec de uma linha e uma função com um erro de propósito (média dividida por `n - 1`).
- Claude com `--setting-sources project`, `--strict-mcp-config`, memória automática desligada por `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` e sem `--bare`.

## S1. AGY

| Pergunta | Resposta | Evidência |
|---|---|---|
| Roda sem terminal, com o veredito em stdout? | **Sim.** Não precisa de pseudo-terminal | `agy -p ... --output-format json`: saída 0 em 8,9 s, JSON em stdout; achou o erro plantado |
| Reporta tokens? | **Sim** | `usage` com `input_tokens`, `output_tokens`, `thinking_tokens`, `cache_read_tokens`, `total_tokens`. No teste, `total` = entrada + saída. Não traz custo em dólar |
| Pode ser restrito a leitura? | **Sim, com regras de negação na própria chamada** | `--settings '{"permissions":{"deny":["write_file(*)","command(*)","execute_url(*)","read_url(*)","mcp(*)"]}}'`: escrita e comando negados, nenhum arquivo criado. Um subagente aberto pelo AGY também foi barrado |
| E sem as regras? | **Escreve e executa** sem perguntar | A mesma tarefa sem `--settings` criou o arquivo e rodou `git --version` |
| Tem limite de turnos? | **Não encontrado** nas opções, no esquema de configuração nem nas páginas lidas da documentação | Existe limite de tempo: `--print-timeout`. Ao estourar, saída 3, `status: ERROR`, `finished_reason: print_timeout` e resposta parcial. Nesse caso o `usage` veio **zerado** |
| Informa a cota? | **Sim, por um comando à parte, com zero token** | `agy usage --json`: `remaining_fraction` e `reset_time` da janela de 5 horas e da semanal, por grupo de modelos |

**Armadilhas encontradas**

1. **A negação por regra não aparece no stderr.** A saída foi 0, com stderr vazio e `status: SUCCESS`. Isso difere do que o design supõe (C26). Ela só aparece em `--output-format stream-json`, no passo da ferramenta com `state: ERROR` e a mensagem `Matches user-configured deny rule`. A documentação descreve um aviso no stderr para outro caso, o de ferramenta que precisaria de aprovação; esse caso não ocorreu nos testes.
2. **O `agy.exe` perde o login quando a pasta inicial é do Linux** (`/home/...`). Falhou em três de três tentativas: no `agy -p`, pediu login e esperou 60 s; no `agy usage`, saiu com erro na hora. Partindo de `/mnt/c/...`, funcionou. Ler arquivos do Linux funcionou com a pasta inicial em `/mnt/c` e `--add-dir \\wsl.localhost\Ubuntu\...`.
3. `num_turns` conta turnos do usuário, não passos do agente. Não serve para limitar o verificador.

## S2. `claude -p`

| Pergunta | Resposta |
|---|---|
| Campos de uso | `total_cost_usd`; `usage` (`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`, `output_tokens`); `modelUsage` por modelo, com `costUSD` e `costBasis: "list"`. Vêm também com assinatura |
| Negação | Saída 0, `subtype: success`, `terminal_reason: completed`. Só `permission_denials` a revela, com ferramenta e entrada |
| Parada por hook | Saída 0, `subtype: success`, `is_error: false`, `result` vazio. Só `terminal_reason: hook_stopped` a revela |
| `--max-turns` | Funciona, embora não apareça no `--help`. Saída 1, `subtype: error_max_turns`, `terminal_reason: max_turns`, `is_error: true`; o uso vem preenchido. Com limite 1, `num_turns` veio 2 |
| Porcentagem de cota (C47) | **Sim, por dois caminhos** (abaixo) |

**Os dois caminhos da cota do Claude**

- **Antes da etapa:** `claude -p "/usage" --output-format json` é um comando local: `num_turns: 0`, custo 0, nenhum token. Traz a porcentagem usada e o horário de volta das duas janelas, mas como **texto em inglês** dentro de `result`, que o `kit` teria de interpretar.
- **Durante a etapa:** com `--output-format stream-json --verbose`, o evento `rate_limit_event` traz `unifiedWindows.five_hour` e `unifiedWindows.seven_day`, com `utilization` e `resetsAt`. Os dois resultados em `json` simples não trouxeram esse dado.

## O que não foi testado

- O formato do erro quando a cota acaba de fato, em nenhum dos dois.
- O `rate_limit_event` com as janelas folgadas. A única amostra veio com a semanal em aviso (`allowed_warning`), então não está provado que ele sempre traz as porcentagens.
- O verificador num diff real, com prompt longo ou com o modelo que será usado de verdade.
- Quanto da cota do Gemini cada chamada consome: a leitura também mudou entre duas consultas sem chamada no meio.
- O bloqueio de toda ferramenta do AGY. As regras cobrem arquivo, comando, URL e MCP; ferramentas como `schedule` e `generate_image` não têm uma ação própria no esquema.

## Consequências propostas para o M2

| Tema do design | Proposta |
|---|---|
| Verificador só leitura (C21, R30) | Passar as regras de negação em toda chamada. A cópia descartável da branch deixa de ser necessária como plano principal |
| Negações do AGY (C26) | Usar `stream-json` e procurar passos com `state: ERROR`, em vez de ler só o stderr |
| Limite do verificador (C27) | **Decidido pelo Leo em 2026-12-17:** só o limite de 30 min, porque os 30 turnos não têm equivalente no AGY |
| M1 da verificação (C29) | A verificação entra em M1, com os tokens do AGY. Exceção a registrar como lacuna: chamada que estoura o tempo |
| Teto antecipado (C47) | Ligar no M2: `agy usage --json` para o Gemini e `/usage` para o Claude, com o `rate_limit_event` como segunda fonte. Se o texto do `/usage` não puder ser lido, vale a regra atual: registrar que o teto não está ativo |

## Pré-requisitos do ambiente

Na hora dos spikes, faltavam `bwrap`, `socat` e um `agy` do Linux. Conferido depois, no mesmo dia:

- **Sandbox do Claude Code no WSL:** `bwrap` 0.9.0 e `socat` 1.8.0.0 instalados. O `bwrap` abriu um sandbox sem rede com sucesso. O sandbox do próprio Claude Code ainda não foi exercitado.
- **AGY no WSL:** resolvido. O Leo trocou um snap da comunidade pelo instalador oficial do Google: `agy` 1.5.32 em `~/.local/bin/agy`, com login. O teste de só leitura foi repetido ali, sem terminal e numa pasta do Linux: achou o erro plantado, e as regras negaram a escrita e o comando (stderr vazio, saída 0, como na armadilha 1). Com isso, a armadilha 2 não afeta o `kit` nesta máquina.
- O Python do Ubuntu é o 3.12.3, que já traz `tomllib`.
