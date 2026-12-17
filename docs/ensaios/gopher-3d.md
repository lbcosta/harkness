# Ensaio do kit no gopher-3d: plano e passagem de bastão

> Escrito em 2026-12-17 pelo Claude; revisado com o **Resultado do passo 0** e atualizado com as decisões do Leo em 2026-12-17 (coordenado pelo Antigravity enquanto a cota semanal do Claude está esgotada até **segunda-feira, 21/12**). Decisão: [ADR 0016](../adr/0016-ensaio-de-estresse-no-gopher-3d.md). Documentos e mensagens ao Leo em português.

## Regras que valem para quem continuar
- Leia `AGENTS.md` do harkness e o `CLAUDE.md` de cada repositório antes de mexer. O texto das regras vence este documento.
- Nunca faça push em `main` ou `develop`; sempre branch e PR. Merge em `main` do harkness só com aprovação do Leo.
- Nada de segredo em arquivo, log ou PR.
- Não gaste a cota do Claude: até segunda (21/12), **não rode `claude -p`**. Por decisão do Leo em 2026-12-17, o ensaio **não espera a renovação do Claude** para o Passo 2: ele prossegue usando **Codex CLI (`openai`, ChatGPT Plus)** e **AGY (`google`, Google AI Pro)** como os dois agentes das tarefas (Passo 0b + Passos 1–3).
- Dúvida sem evidência no repositório: pare e escreva a pergunta para o Leo no PR.

## Fatos conferidos (2026-12-17)
- **gopher-3d** (`lbcosta/gopher-3d`): Godot 4.8, GDScript, 11.770 linhas de `.gd` em `src/` e `tests/`, 229 arquivos rastreados fora de `addons/` (738 no total contando `addons/gdUnit4`). Base `develop` (Git Flow); o ruleset ativo no GitHub (`main e develop`, ID `29758629`) exige PR com merge commit (`allowed_merge_methods: ["merge"]`), sem `required_status_checks` nem `required_signatures` no servidor (a assinatura 1Password é local na máquina Windows do mantenedor; se falhar com `failed to fill whole buffer`, repita uma vez). O `CLAUDE.md` exige Windows nativo (`C:\Users\leoba\gopher-3d`, PowerShell, `tools\*.cmd`) por causa do harness visual 3D (`Forward+` na GPU), mas `gdtoolkit 4.8.0` e o binário Linux `Godot_v4.8-stable_linux.x86_64 --headless` rodam toda a suíte lógica (`gdUnit4`, 39 suítes / 326 casos) em Ubuntu 24.04 / WSL2. CI em `windows-latest`.
- Comandos Windows (referência do `CLAUDE.md` / CI): `tools\testes.cmd` (todos; um arquivo: `-a tests/test_x.gd`; saída 100 = teste reprovado, 105 = erro de script), `tools\lint.cmd`, `tools\formato.cmd`.
- Processo próprio: `/vai` (Claude orquestra e verifica, `agy` implementa — papéis invertidos em relação ao `kit`). Etapas E0–E4 fechadas; E5 aberta com as issues **48** (Casal, Filhote e Herança), **49** (família no Painel) e **50** (calibrar a população). Hooks em `.claude/settings.json`:
  - o `PreToolUse` `guarda-git.ps1` (`matcher: "Bash|PowerShell"`) **não dispara** no `kit`, porque `route.toml` restringe `--tools` a `Read,Grep,Glob,Edit,Write`;
  - quem dispara em todo `Edit` e `Write` das etapas `spec` e `write` é o `PostToolUse` `formata-gdscript.ps1` (`matcher: "Edit|Write"`), que chama `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_PROJECT_DIR}/.claude/hooks/formata-gdscript.ps1"`.
  Além disso, o texto da issue 48 traz `Não pode mudar: tests/**` (regra do `/vai`), mas `tests/test_family.gd` ainda não existe em `develop` e no `kit` o escritor cria os testes.
- **kit** (`harkness/template/kit/`, Python 3.12 stdlib): os portões (`[gates] commands` em `ai-kit.toml`) são comandos de shell livres (`subprocess.run(..., shell=True)`), então Godot não exige código novo. Config lida da branch base (`[merge] base_branch`). O `claude -p` das etapas `spec` e `write` usa `--setting-sources project`, logo **carrega o `.claude/settings.json` e o `CLAUDE.md` do projeto**: o hook `formata-gdscript.ps1` (`PostToolUse` em `Edit|Write`) e o papel de "orquestrador" do `CLAUDE.md` interferem.
- **Comparação**: imagin3d teve 4 mudanças (`changes/001`–`004` na `main` do imagin3d), todas de primeira. Use `changes/*/metrics.json` como referência de formato (nota: são anteriores ao PR 21 do `harkness`, então ainda não trazem `summary.tokens` que o `kit` atual grava).

## Passo 0. Spike de plataforma (sem IA paga)
Objetivo: descobrir onde o kit roda para o gopher-3d.
1. No clone do harkness, rode os testes reais do kit (`python3 -m unittest discover -s tests -t . -v` na raiz e `cd template && python3 -m kit.negative_tests`; note que `python3 -m unittest discover -s template` executa `0 tests`). Confira também as incompatibilidades potenciais do `kit` em Windows nativo (`path`, `shell=True`, `shlex.split`, `os.killpg`, comandos POSIX nos testes) e simule o laço com `kit.fake_model` + portões reais em uma cópia descartável do `gopher-3d`.
2. Confira as ferramentas disponíveis: no ambiente Linux/WSL (`python3`, `gdlint`, `gdformat`, `godot --headless`, `gitleaks`) e, na máquina do Leo (WSL/Windows, quando aplicável): `claude --version`, `agy --version`, `agy models`, `gh auth status`, `gitleaks version`, `godot` via `tools\godot.cmd --version`.
3. Decida e escreva, em seção **Resultado do passo 0** neste arquivo: onde o kit roda (Windows nativo ou WSL apontando para `C:\` ou WSL nativo), e a lista de correções necessárias.
4. Correções no `kit` vão por PR no harkness, com teste, e só com defeito reproduzido (ADR 0016).

## Resultado do passo 0 (2026-12-17)

### Onde o spike rodou
Executado na VM Linux remota Ubuntu 24.04 x86_64 do Antigravity (mesma base de SO e Python 3.12 do WSL2 Ubuntu do Leo), usando apenas Python local, `kit.fake_model`, `gitleaks 8.30.1`, `gdtoolkit 4.8.0` (`gdlint`/`gdformat`) e `Godot 4.8-stable` (`Godot_v4.8-stable_linux.x86_64`), **sem chamar `claude -p` nem `agy -p`**. Cruzado com os spikes M1/M2 rodados na máquina do Leo (`docs/sdlc/ai-kit/anexos/spikes-m1.md`).

### Comparativo das plataformas e decisão recomendada
- **Windows nativo (`nt`): descartado.** Incompatibilidades confirmadas no `kit` atual:
  1. `os.killpg` e `signal.SIGKILL` em `template/kit/agents.py:65` não existem no Windows (`AttributeError` em qualquer timeout).
  2. `Change.relative()` em `template/kit/state.py:33` usa `str(Path.relative_to(...))` — em `PureWindowsPath("C:/repo/changes/001/spec.md").relative_to(PureWindowsPath("C:/repo"))` produz `'changes\\001\\spec.md'`, que não casa com `'changes/001/spec.md'` devolvido por `git status --porcelain` em `loop.py` (`_spec`, `_write`, `_after_verifier_call`, `_records_exclude`), fazendo a etapa `spec` descartar a própria spec como arquivo estranho.
  3. `shlex.split` em `agents._command`, `forge._gh` e `quota.agy_percent` remove barras invertidas de caminhos Windows (`shlex.split(r"C:\Users\leoba\Python312\python.exe ...")` vira `'C:UsersleobaPython312python.exe'`), e `subprocess.Popen` sem `shell=True` não resolve `.cmd`.
  4. `kit/negative_tests.py` e `tests/kit/` usam comandos POSIX nos portões (`true`, `test ! -f`, `seq`, `grep`).
  5. O sandbox nativo do Claude Code (`bwrap`, exigido por R30/CA29) e o `design técnico` do MVP pressupõem WSL2; no Windows há ainda o risco de popup/falha do 1Password (`failed to fill whole buffer`) em ~8 commits automáticos por mudança e ausência de Python fora do `uv` (`gopher-3d/docs/etapas.md`). Portar o `kit` inteiro para Windows violaria a ADR 0005.
- **WSL2 em `/mnt/c` chamando `tools\*.cmd`: descartado.** `gates.py` roda `subprocess.run(..., shell=True)` (`/bin/sh`), onde `tools\*.cmd` não executa sem `cmd.exe /c`, e trabalhar sobre `/mnt/c` via 9P sofre degradação severa de I/O além de atritos de `fileMode` e CRLF.
- **WSL2 Ubuntu em pasta Linux (`~/...`, como no `imagin3d`): decisão confirmada.** Toda a suíte lógica do `gopher-3d` (inclusive a issue 48, `tipo:logica`) roda sem GPU em Ubuntu 24.04 instalando apenas `gdtoolkit==4.8.0` (`uv tool install gdtoolkit==4.8.0`) e `Godot_v4.8-stable_linux.x86_64` headless (`GODOT_BIN`), enquanto o CI do GitHub (`windows-latest`) continua validando os `.cmd` no Windows em cada PR.

### Evidências colhidas (sem IA paga)
- **Testes do Harkness:**
  - `python3 -m unittest discover -s template`: `Ran 0 tests in 0.000s` (`NO TESTS RAN`, exit `5`) — o comando citado na versão anterior deste plano estava incorreto.
  - Suíte real (`python3 -m unittest discover -s tests -t . -v` e `cd template && python3 -m kit.negative_tests`): **87/87 testes unitários aprovados**, **23/23 cenários negativos bloqueados** e `gitleaks` limpo.
- **Suíte real do `gopher-3d` em Ubuntu 24.04:**
  - `gdlint src tests` e `gdformat --check src tests`: exit `0`.
  - `$GODOT_BIN --headless --path . --import` + `gdUnit4` (`GdUnitCmdTool.gd`): **39/39 suítes (326/326 casos) aprovadas com `CI=1`**.
  - `tests/test_tick_cost.gd` sem `CI=1` na VM compartilhada: `2.295 ms` isolado (e `2.677 ms` sob carga paralela) contra o teto de `2.000 ms` calibrado na máquina Windows do mantenedor (`exit 100`). O próprio teste já ignora essa assertiva quando `CI` está definido (`if not OS.has_environment("CI"):`), logo o portão no Linux roda com `CI=1`.
- **Simulação ponta a ponta no clone descartável do `gopher-3d` com `kit.fake_model` + portões reais (`gdlint`, `gdformat`, `godot --headless --import` + `GdUnitCmdTool.gd`, `gitleaks`):**
  - **Sub-teste 3A (sem `__pycache__/` no `.gitignore`):** `python3 -m kit new` falhou na hora (`exit 1`, `kit: the working tree has uncommitted changes`) porque o `import kit` cria `?? kit/__pycache__/` antes da checagem do working tree.
  - **Sub-teste 3B (laço completo criando `src/sim/spike_probe.gd` e `tests/test_spike_probe.gd`):**
    - `python3 -m kit.negative_tests` dentro do `gopher-3d`: `23 of 23 scenarios blocked` (`exit 0`).
    - `spec`, `write` e `gates` passaram de primeira.
    - **Defeito reproduzido com `*.gd.uid` gerados pelo `godot --import`:** o portão `test` rodou `godot --headless --import`, que criou `src/sim/spike_probe.gd.uid` e `tests/test_spike_probe.gd.uid` fora de `changes/` (arquivos `.uid` não estão no `.gitignore` do `gopher-3d`). Como `_gates()` commita apenas `changes/NNN/`, os `.gd.uid` ficaram untracked ao entrar em `_verify()`. Na 1ª chamada do verificador (`agy`), `_after_verifier_call()` os encontrou via `_changed_files()`, registrou `"ok": false` (`"the verifier wrote files: src/sim/spike_probe.gd.uid, tests/test_spike_probe.gd.uid"`), apagou os `.uid` com `_discard()` e **acionou o verificador reserva (`claude`) na mesma rodada** (que falhou no mock por não haver 3ª resposta e contou `verify_attempts = 1`). Na tentativa 2, com a árvore limpa pelo `_discard()`, o `agy` aprovou e a mudança terminou `merged` — porém **sem** os `.gd.uid` gerados.

### Decisões do Leo após o Passo 0 (2026-12-17)
1. **Plataforma:** confirmado **WSL2 Ubuntu em pasta Linux (`~/...`)** com `gdtoolkit 4.8.0` e `Godot 4.8-stable` Linux headless.
2. **Branch isolada no `gopher-3d`:** o ensaio usa uma branch base dedicada **`ensaio/kit`** cortada de `develop` (`[merge] base_branch = "ensaio/kit"`), mantendo `develop` intocada durante o experimento; se o Leo aprovar o resultado ao final, mescla com `develop`.
3. **Configuração na branch `ensaio/kit`:** adaptar toda a configuração da branch nova para o `kit` — remover os hooks PowerShell de `.claude/settings.json` (evitando disparo de `powershell.exe` em `Edit|Write`), alinhar `AGENTS.md` (lido pelo Codex) e `CLAUDE.md` ao papel de escritor do `kit` com `/vai` pausado, adicionar `__pycache__/` ao `.gitignore` e limpar `*.uid` não rastreados gerados pelo `godot --import` ao fim do portão `test` (`rc=$?; git clean -qf -- '*.uid'; exit $rc`), mantendo `CI=1` nos testes headless.
4. **Preços de lista (`[prices]` em `ai-kit.toml`):** confirmados nas páginas oficiais e incluídos no ensaio:
   - `gemini-4-neon`: `input_usd_per_mtok = 3.0`, `output_usd_per_mtok = 15.0` (`aistudio.google.com/docs/pricing`)
   - `gpt-6.3-astra`: `input_usd_per_mtok = 8.0`, `output_usd_per_mtok = 40.0` (`developers.openai.com/api/docs/pricing`)
   - `gpt-6.2-sol`: `input_usd_per_mtok = 2.0`, `output_usd_per_mtok = 10.0` (`developers.openai.com/api/docs/pricing`)
5. **Agentes do laço sem esperar segunda-feira:** não esperar a renovação da cota do Claude; prosseguir no Passo 2 usando **Codex CLI (`openai`, ChatGPT Plus)** e **AGY (`google`, Google AI Pro)** como os dois agentes das tarefas.

## Passo 0b. Spike S3 do Codex CLI e adaptador `openai` no `kit`
- **Por que antes do Passo 1:** `template/kit/config.py` (`ROLE_AGENTS`) hoje só aceita `anthropic` (`claude`) em `spec`, `write` e `fallback`, e a [ADR 0015](../adr/0015-tiers-de-modelo-por-papel.md) exige spike + isolamento equivalente ao do Claude Code (R30) antes de habilitar outro provedor num papel.
- **Par de papéis recomendado:**
  - **Construtor e reserva = `openai` (`codex exec`)**: `spec` Tier 1 (`gpt-6.3-astra`, `medium`), `write` Tier 2 (`gpt-6.2-sol`, `medium`), `fallback` Tier 1 (`gpt-6.3-astra`, `medium`), usando `--json --ephemeral --ignore-user-config --sandbox workspace-write` (que usa `bubblewrap` no Linux/WSL com rede desligada por padrão, cumprindo R30/CA29) e `--sandbox read-only` no reserva.
  - **Verificador = `google` (`agy -p`)**: `verify` Tier 2 (`gemini-4-neon`, `medium`), reaproveitando o adaptador só-leitura já provado no Spike S1 e no M2 (já que `agy -p` não possui sandbox `bwrap` de escrita restrita à pasta).
- **O que o Spike S3 confere no WSL2 do Leo:**
  - versões e login (`codex --version`, `codex login status`, `agy --version`, `gitleaks version`, `bwrap --version`);
  - formato JSONL de `codex exec --json` (`thread.started`, `turn.completed`, `turn.failed`, campos de `usage`, e eventual evento de cota);
  - bloqueio de escrita em `--sandbox read-only` e bloqueio de rede em `--sandbox workspace-write`;
  - aceitação de `gpt-6.3-astra` com esforço `medium` no plano ChatGPT Plus (e como `codex exec` restringe escrita de `spec` a `changes/NNN/spec.md` ou descarta fora dela em `loop.py`).
- **Entrega:** o adaptador entra por PR próprio no `harkness` (com **ADR 0017** atualizando a ADR 0015 onde ela exigia esperar marco próprio, fixtures reais capturadas em `tests/kit/fixtures/cli/`, testes unitários e cenários negativos).

## Passo 1. Instalar o kit numa branch isolada do gopher-3d (sem rodar o laço)
Crie a branch base **`ensaio/kit`** a partir de `develop` no `gopher-3d` e abra um PR da branch `ensaio/instalar-kit` -> `ensaio/kit`. Copie `template/kit/` (já com o adaptador `openai` do Passo 0b), `route.toml`, `model-tiers.toml` e `ai-kit.toml` do harkness `main` (referência: PR 2 e PR 12 do imagin3d). Configure a branch nova para o `kit`:
- **`ai-kit.toml`:**
  - `[merge] base_branch = "ensaio/kit"`.
  - `[providers]`: `spec = ["openai"]`, `write = ["openai"]`, `verify = ["google", "openai"]`.
  - `[prices]`: entradas para `gemini-4-neon` (`3.0 / 15.0`), `gpt-6.3-astra` (`8.0 / 40.0`) e `gpt-6.2-sol` (`2.0 / 10.0`).
  - `[gates] commands` para rodar no WSL2 Ubuntu:
    - `lint`: `gdlint src tests`
    - `format`: `gdformat --check src tests`
    - `test`: `mkdir -p .godot && "$GODOT_BIN" --headless --path . --import > .godot/import.log 2>&1 && CI=1 "$GODOT_BIN" --headless --path . -s -d --remote-debug tcp://127.0.0.1:0 res://addons/gdUnit4/bin/GdUnitCmdTool.gd --ignoreHeadlessMode -c -rd .godot/relatorios -a tests; rc=$?; git clean -qf -- '*.uid'; exit $rc`
    - `secrets`: `gitleaks git --no-banner --redact --log-opts=ensaio/kit..HEAD .`
  - `human_review_paths`: os padrões do template mais `AGENTS.md`, `project.godot`, `addons/**`, `tools/**`, `docs/spec/**`, `GLOSSARY.md`, `docs/adr/**`.
- **`.gitignore`:** incluir `__pycache__/` (obrigatório; sem ele, o `kit` recusa rodar por causa de `kit/__pycache__/`). `changes/` não vai para o `.gitignore`.
- **Governança e hooks na branch `ensaio/kit`:**
  - Remover os hooks PowerShell de `.claude/settings.json` (ou esvaziar `hooks`), evitando erro de `powershell.exe` em `Edit|Write`.
  - Atualizar `AGENTS.md` (lido pelo Codex) e o topo do `CLAUDE.md` para instruir o escritor do `kit`: seguir a spec aprovada em `changes/NNN/spec.md`, editar código e testes, e não usar `/vai` (que fica pausado durante o ensaio).
Abra o PR para `ensaio/kit` no `gopher-3d` e **pare para o Leo** revisar/aprovar (pois toca `CLAUDE.md`, `.claude/**` e arquivos do `kit/`).

## Passo 2. Três mudanças (WSL2 do Leo, com Codex + AGY)
Rode o laço (`python3 -m kit new/advance/approve`, como no imagin3d) no WSL2 Ubuntu, a partir de `ensaio/kit`, em ordem crescente de ambiguidade:
- **2a**: uma correção ou fatia pequena de lógica — sugestão: primeira fatia da issue 48 (`Colony.name_of(id)` + campos base `mate`, `parent_ids`, `child_ids` em `Gopher`, com testes), pois o backlog aberto do `gopher-3d` não tem issue pequena de bug e a entrega continua útil se `ensaio/kit` for mesclada em `develop`.
- **2b**: restante da issue **48**, Casal, Filhote e Herança (REP-*): toca vários arquivos, tem testes por ID de regra (na intenção para o `kit`, remover a restrição `Não pode mudar: tests/**`, pois `tests/test_family.gd` ainda não existe e o escritor do `kit` escreve os testes).
- **2c**: uma intenção **vaga de propósito, escrita pelo Leo**, para forçar perguntas na spec e reprovação. Se o gopher-3d se mostrar inviável, repita no imagin3d.
Orçamento: `max_cost_usd = 15` por mudança; confira as cotas do ChatGPT Plus e do Google AI Pro antes de cada uma.

## Passo 3. Relatório
Compare com as issues E4 feitas pelo `/vai` (só referência). Registre em `docs/ensaios/gopher-3d.md`, seção **Resultado**: reprovações, perguntas na spec, defeitos do kit, custo, tempo, plataforma. Métricas ficam fora do M6.

## Perguntas em aberto para o Leo
- Aprovação explícita do merge do PR 24 em `main` do `harkness`.
- Confirmação do par de papéis **Codex construtor/reserva + AGY verificador** (ADR 0017) e saída do Spike S3 no WSL2.
- Escolha de `2a` (sugestão: fatia `Colony.name_of` + campos base de família da Issue 48) e texto da intenção vaga `2c`.
