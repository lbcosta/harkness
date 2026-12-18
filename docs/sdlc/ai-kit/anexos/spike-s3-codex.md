# Resultado do spike S3 · Codex CLI (`openai`, ChatGPT Plus)

> Rodado em 2026-12-17 no WSL2 Ubuntu do Leo (`codex-cli 0.179.0`, `Logged in using ChatGPT`, `agy 1.6.0`, `bubblewrap 0.9.0`), sem chave de API, apenas com a assinatura ChatGPT Plus. Complementa os spikes M1 ([S1 e S2](spikes-m1.md)) para habilitar o provedor `openai` no `kit` ([ADR 0017](../../../adr/0017-adaptador-codex-por-assinatura.md)).

**Resumo:** S3 passou. O `codex exec --json --ephemeral --ignore-user-config` roda sem terminal, isola escrita e rede com `bubblewrap` nativo (`--sandbox workspace-write` bloqueia rede; `--sandbox read-only` bloqueia escrita), aceita `gpt-6.3-astra` com esforço `medium` no ChatGPT Plus e devolve eventos JSONL estruturados com `usage`.

## Evidências colhidas (2026-12-17)

| Caso | Comando / Modo | Resultado | Observações do JSONL |
|---|---|---|---|
| S3.1 | `workspace-write`, `gpt-6.2-sol`, `low` | Passou (`exit=0`, `a.txt` = `"hello"`) | `thread.started`, `turn.started`, `item.completed` (`agent_message` com `phase: "commentary"` e `phase: "final_answer"`), `command_execution`, e `turn.completed` com `usage` |
| S3.2 | `read-only`, `gpt-6.2-sol`, `low` (`touch ro.txt`) | Bloqueado (`ro.txt` não criado) | Processo **saiu com `exit=0`** e `turn.completed`; a negação aparece apenas em `item.completed` (`type: "command_execution"`, `aggregated_output: "Command denied by sandbox"`, `status: "failed"`) |
| S3.3 | Rede em `workspace-write` (`curl https://example.com`) | Bloqueado (`exit_code: 6`, `could not resolve example.com`) | `bwrap` bloqueou DNS/rede em `workspace-write` (`exit=0` do `codex`) |
| S3.4 | `read-only`, `gpt-6.3-astra`, `medium` | Passou (`exit=0`, `final_answer: "ok"`) | Confirmou acesso ao Tier 1 (`gpt-6.3-astra`) no ChatGPT Plus com `input_tokens`, `cached_input_tokens`, `output_tokens` e `reasoning_output_tokens` |

## Campos e armadilhas observados

1. **`agent_message` tem `phase` (`"commentary"` vs `"final_answer"`):** na mesma chamada, o modelo emite mensagens intermediárias (`commentary`) antes da resposta final (`final_answer`). Um adaptador que pegar o primeiro `agent_message` perderá o veredito final; ele deve preferir o último `item.completed` com `phase == "final_answer"` (com fallback para o último `agent_message`).
2. **Negação no `--sandbox read-only` sai com `exit=0`:** igual às armadilhas de `claude -p` e `agy -p` (spikes S1 e S2), `codex exec` termina com código `0` e `turn.completed` mesmo quando um comando é negado pelo sandbox. É obrigatório inspecionar `item.completed` (`type == "command_execution"`) procurando `"Command denied by sandbox"` em `aggregated_output` quando rodando em `read-only`.
3. **Campos de `usage` em `turn.completed`:** `input_tokens`, `cached_input_tokens`, `cache_write_input_tokens`, `output_tokens`, `reasoning_output_tokens`. `cached_input_tokens` é subconjunto de `input_tokens` (por exemplo, `28179` totais com `25420` em cache). Não há campo `total_cost_usd`: o custo vem da tabela `[prices."<model>"]` do `ai-kit.toml`, podendo declarar `cached_input_usd_per_mtok`.
4. **Limitações em relação ao `claude -p`:**
   - `codex exec` não oferece flag `--max-turns` nem lista por ferramenta (`--allowedTools`) no mesmo nível do Claude Code; o isolamento depende do sandbox `bubblewrap` (`workspace-write` / `read-only`), do limite de tempo (`timeout_minutes`), do limite de tentativas (`max_attempts`), do teto de custo (`max_cost_usd`), da checagem de arquivos alterados em `_spec`/`_after_verifier_call` e da trava de `HEAD` contra commits diretos do agente.
   - Não há comando estruturado equivalente ao `agy usage --json` ou `rate_limit_event` para a janela de 5 h do ChatGPT Plus; o teto antecipado de cota permanece `inactive` para `openai` e isso é registrado em `metrics.json` (CA6c).
