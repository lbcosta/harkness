# 0017. Adaptador do Codex CLI (`openai`) por assinatura no `kit`

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** decisão do Leo no ensaio do `gopher-3d` (2026-12-17) e [Spike S3](../sdlc/ai-kit/anexos/spike-s3-codex.md). Complementa as ADRs [0004](0004-claude-code-e-gemini-por-assinatura.md) e [0015](0015-tiers-de-modelo-por-papel.md) sem substituí-las.

## Contexto
A [ADR 0015](0015-tiers-de-modelo-por-papel.md) deixou a OpenAI em `model-tiers.toml` apenas como referência até haver um spike e um adaptador com isolamento equivalente ao do Claude Code (R30). Com a cota semanal do Claude esgotada em 2026-12-17, o Leo decidiu prosseguir no ensaio do `gopher-3d` usando Codex CLI (`openai`, assinatura ChatGPT Plus) e AGY (`google`, assinatura Google AI Pro), e confirmou o Spike S3 em seu WSL2 (`codex-cli 0.179.0`, `bubblewrap 0.9.0`).

## Decisão
- Habilitar o provedor `openai` via `codex exec` nos papéis `spec`, `write`, `verify` e `fallback` em `template/kit/config.py` (`ROLE_AGENTS`), mantendo `anthropic` e `google` com os papéis originais.
- **Isolamento por etapa (R30):**
  - `spec` e `write` executam `codex exec --json --ephemeral --ignore-user-config --sandbox workspace-write -m <model> -c model_reasoning_effort="<effort>"` (o `bubblewrap` isola escrita na pasta de trabalho e desliga rede por padrão).
  - `verify` e `fallback` executam o mesmo comando com `--sandbox read-only`, e qualquer `item.completed` (`type: "command_execution"`) com `"Command denied by sandbox"` em `aggregated_output` invalida a chamada mesmo com saída `0`.
  - Sem `--max-turns` nativo no `codex exec`, valem `timeout_minutes`, `max_attempts`, `max_cost_usd` e a verificação de arquivos alterados pelo `kit`.
- **Trava de `HEAD` (CA2, R30):** como `--sandbox workspace-write` permite rodar `git` localmente, o `kit` grava o `HEAD` antes de toda chamada (`spec`, `write` e `verify`); se o agente criar commits diretamente, o `kit` reverte com `git reset --hard <head_before>`, limpa a árvore e reprova a tentativa (parando a mudança em `spec` ou contando falha no escritor/verificador).
- **Preços em cache (`[prices."<model>"]`):** aceitar opcionalmente `cached_input_usd_per_mtok` em `ai-kit.toml`. Quando omitido, toda a entrada continua a preço cheio (C29, caso do Gemini); quando informado, `cached_input_tokens` (subconjunto de `input_tokens`) usa a tarifa de cache hit.
- **Leitura de cota (CA6c):** sem leitura estruturada da janela de 5 h no `codex`, o teto antecipado de cota para `openai` fica registrado como `inactive` em `metrics.json`.

## Consequências
O `kit` passa a rodar ponta a ponta com `openai` escrevendo e `google` verificando (além do par original `anthropic` + `google`), sem chave de API e usando as mesmas travas de isolamento e métricas. Os valores padrão do `template/ai-kit.toml` (`anthropic` + `google`) não mudam.
