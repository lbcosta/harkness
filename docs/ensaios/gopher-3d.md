# Ensaio do kit no gopher-3d: plano e passagem de bastão

> Escrito em 2026-12-17 pelo Claude, para o **Antigravity (AGY)** seguir sozinho; revisado e atualizado com o **Resultado do passo 0** em 2026-12-17. A cota do Claude do Leo está em ~1% e só renova na **segunda-feira (21/12)**. Decisão: [ADR 0016](../adr/0016-ensaio-de-estresse-no-gopher-3d.md). Documentos e mensagens ao Leo em português.

## Regras que valem para quem continuar
- Leia `AGENTS.md` do harkness e o `CLAUDE.md` de cada repositório antes de mexer. O texto das regras vence este documento.
- Nunca faça push em `main` ou `develop`; sempre branch e PR. Merge em `main` do harkness só com aprovação do Leo.
- Nada de segredo em arquivo, log ou PR.
- Não gaste a cota do Claude: até segunda, **não rode `claude -p`** (o laço real, passo 2, fica para depois da renovação). Os passos 0 e 1 não usam IA paga.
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
Executado na VM Linux remota Ubuntu 24.04 x86_64 do Antigravity (mesma base de SO e Python 3.12 do WSL2 Ubuntu do Leo), usando apenas Python local, `kit.fake_model`, `gitleaks 8.30.1`, `gdtoolkit 4.8.0` (`gdlint`/`gdformat`) e `Godot 4.8-stable` (`Godot_v4.8-stable_linux.x86_64`), **sem chamar `claude -p` nem `agy -p`**. Cruzado com os spikes M1/M2 rodados na máquina do Leo (`docs/sdlc/ai-kit/anexos/spikes-m1.md`). Antes do Passo 2, vale conferir no WSL do Leo: `claude --version && agy --version && gitleaks version`.

### Comparativo das plataformas e decisão recomendada
- **Windows nativo (`nt`): descartado.** Incompatibilidades confirmadas no `kit` atual:
  1. `os.killpg` e `signal.SIGKILL` em `template/kit/agents.py:65` não existem no Windows (`AttributeError` em qualquer timeout).
  2. `Change.relative()` em `template/kit/state.py:33` usa `str(Path.relative_to(...))` — em `PureWindowsPath("C:/repo/changes/001/spec.md").relative_to(PureWindowsPath("C:/repo"))` produz `'changes\\001\\spec.md'`, que não casa com `'changes/001/spec.md'` devolvido por `git status --porcelain` em `loop.py` (`_spec`, `_write`, `_after_verifier_call`, `_records_exclude`), fazendo a etapa `spec` descartar a própria spec como arquivo estranho.
  3. `shlex.split` em `agents._command`, `forge._gh` e `quota.agy_percent` remove barras invertidas de caminhos Windows (`shlex.split(r"C:\Users\leoba\Python312\python.exe ...")` vira `'C:UsersleobaPython312python.exe'`), e `subprocess.Popen` sem `shell=True` não resolve `.cmd`.
  4. `kit/negative_tests.py` e `tests/kit/` usam comandos POSIX nos portões (`true`, `test ! -f`, `seq`, `grep`).
  5. O sandbox nativo do Claude Code (`bwrap`, exigido por R30/CA29) e o `design técnico` do MVP pressupõem WSL2; no Windows há ainda o risco de popup/falha do 1Password (`failed to fill whole buffer`) em ~8 commits automáticos por mudança e ausência de Python fora do `uv` (`gopher-3d/docs/etapas.md`). Portar o `kit` inteiro para Windows violaria a ADR 0005.
- **WSL2 em `/mnt/c` chamando `tools\*.cmd`: descartado.** `gates.py` roda `subprocess.run(..., shell=True)` (`/bin/sh`), onde `tools\*.cmd` não executa sem `cmd.exe /c`, e trabalhar sobre `/mnt/c` via 9P sofre degradação severa de I/O além de atritos de `fileMode` e CRLF.
- **WSL2 Ubuntu em pasta Linux (`~/...`, como no `imagin3d`): decisão recomendada.** Toda a suíte lógica do `gopher-3d` (inclusive a issue 48, `tipo:logica`) roda sem GPU em Ubuntu 24.04 instalando apenas `gdtoolkit==4.8.0` (`uv tool install gdtoolkit==4.8.0`) e `Godot_v4.8-stable_linux.x86_64` headless (`GODOT_BIN`), enquanto o CI do GitHub (`windows-latest`) continua validando os `.cmd` no Windows em cada PR.

### Evidências colhidas (sem IA paga)
- **Testes do Harkness:**
  - `python3 -m unittest discover -s template`: `Ran 0 tests in 0.000s` (`NO TESTS RAN`, exit `5`) — o comando citado na versão anterior deste plano estava incorreto.
  - Suíte real (`python3 -m unittest discover -s tests -t . -v` e `cd template && python3 -m kit.negative_tests`): **87/87 testes unitários aprovados**, **23/23 cenários negativos bloqueados** e `gitleaks` limpo.
- **Suíte real do `gopher-3d` em Ubuntu 24.04:**
  - `gdlint src tests` e `gdformat --check src tests`: exit `0`.
  - `$GODOT_BIN --headless --path . --import` + `gdUnit4` (`GdUnitCmdTool.gd`): **39/39 suítes (326/326 casos) aprovadas com `CI=1`**.
  - `tests/test_tick_cost.gd` sem `CI=1` na VM compartilhada: `2.295 ms` isolado (e `2.677 ms` sob carga paralela) contra o teto de `2.000 ms` calibrado na máquina Windows do mantenedor (`exit 100`). O próprio teste já ignora essa assertiva quando `CI` está definido (`if not OS.has_environment("CI"):`), logo o portão no Linux deve rodar com `CI=1` (ou o teto local ser ignorado no ensaio).
- **Simulação ponta a ponta no clone descartável do `gopher-3d` com `kit.fake_model` + portões reais (`gdlint`, `gdformat`, `godot --headless --import` + `GdUnitCmdTool.gd`, `gitleaks`):**
  - **Sub-teste 3A (sem `__pycache__/` no `.gitignore`):** `python3 -m kit new` falhou na hora (`exit 1`, `kit: the working tree has uncommitted changes`) porque o `import kit` cria `?? kit/__pycache__/` antes da checagem do working tree.
  - **Sub-teste 3B (laço completo criando `src/sim/spike_probe.gd` e `tests/test_spike_probe.gd`):**
    - `python3 -m kit.negative_tests` dentro do `gopher-3d`: `23 of 23 scenarios blocked` (`exit 0`).
    - `spec`, `write` e `gates` passaram de primeira.
    - **Defeito reproduzido com `*.gd.uid` gerados pelo `godot --import`:** o portão `test` rodou `godot --headless --import`, que criou `src/sim/spike_probe.gd.uid` e `tests/test_spike_probe.gd.uid` fora de `changes/` (arquivos `.uid` não estão no `.gitignore` do `gopher-3d`). Como `_gates()` commita apenas `changes/NNN/`, os `.gd.uid` ficaram untracked ao entrar em `_verify()`. Na 1ª chamada do verificador (`agy`), `_after_verifier_call()` os encontrou via `_changed_files()`, registrou `"ok": false` (`"the verifier wrote files: src/sim/spike_probe.gd.uid, tests/test_spike_probe.gd.uid"`), apagou os `.uid` com `_discard()` e **acionou o verificador reserva (`claude`) na mesma rodada** (que falhou no mock por não haver 3ª resposta e contou `verify_attempts = 1`). Na tentativa 2, com a árvore limpa pelo `_discard()`, o `agy` aprovou e a mudança terminou `merged` — porém **sem** os `.gd.uid` gerados.

### Lista de correções e decisões necessárias antes do Passo 2
1. **Hooks do projeto em `claude -p` (defeito geral / R25):** o `PostToolUse` (`Edit|Write`) em `.claude/settings.json` chama `powershell.exe` para rodar `formata-gdscript.ps1`. Como `claude -p` usa `--setting-sources project`, o hook dispara na etapa `spec` e `write` (e falha ou trava no WSL). Opções: corrigir no `kit` (`"disableAllHooks": true` nas settings inline em `agents.py`, a confirmar na CLI real na segunda, alinhado a R25) ou remover/neutralizar `.claude/settings.json` apenas no branch do ensaio no Passo 1.
2. **Artefatos criados pelos portões fora de `changes/` (`*.gd.uid`):** reproduzido no Sub-teste 3B — qualquer arquivo `.gd` novo criado pelo escritor gera um `.gd.uid` no `godot --import` do portão `test`, o que dispara falso alarme de escrita no verificador, aciona o reserva e perde o `.uid`. Opções: corrigir no `kit` (verificar `git status` sujo após `_gates()` / antes de `_verify()` — incorporando ou limpando conforme regra explícita) ou fazer o comando de portão do `gopher-3d` rodar o `--import` apenas quando necessário e limpar/não deixar `.uid` untracked (ou testar em cópia).
3. **`.gitignore` no `gopher-3d` (Passo 1):** adicionar obrigatoriamente `__pycache__/` (e manter `CI=1` no portão de testes no WSL para `test_tick_cost.gd` não reprovar por CPU da VM).
4. **Branch base do ensaio no `gopher-3d` (`base_branch`):** escolher entre criar uma branch base isolada `ensaio/kit` a partir de `develop` (para o `kit` abrir e mesclar os PRs do ensaio nela sem sujar `develop` com `kit/` e `changes/`) ou usar `develop` diretamente (o que exige mesclar o PR de instalação do Passo 1 em `develop`).
5. **Conflito de papéis com `CLAUDE.md` e texto da Issue 48:** ajustar o topo do `CLAUDE.md` no branch do ensaio (proposto no PR do Passo 1, sem merge automático por R29) e, no Passo 2b, remover a restrição `Não pode mudar: tests/**` herdada do `/vai` (já que `tests/test_family.gd` não existe em `develop` e no `kit` o escritor cria os testes).

## Passo 1. Instalar o kit num branch do gopher-3d (sem rodar o laço)
Branch `claude/instalar-kit` a partir da branch base escolhida (`ensaio/kit` ou `develop`). Copie `template/kit/`, `route.toml`, `model-tiers.toml` e `ai-kit.toml` do harkness `main` (veja como foi no imagin3d: PR 2 e PR 12). Configure `ai-kit.toml`:
- `[merge] base_branch = "<develop ou ensaio/kit>"`.
- `[gates] commands` para rodar no WSL Ubuntu:
  - `lint`: `gdlint src tests`
  - `format`: `gdformat --check src tests`
  - `test`: `mkdir -p .godot && "$GODOT_BIN" --headless --path . --import > .godot/import.log 2>&1 && CI=1 "$GODOT_BIN" --headless --path . -s -d --remote-debug tcp://127.0.0.1:0 res://addons/gdUnit4/bin/GdUnitCmdTool.gd --ignoreHeadlessMode -c -rd .godot/relatorios -a tests` (tratando a criação de `*.gd.uid` conforme decidido no Passo 0)
  - `secrets`: `gitleaks git --no-banner --redact --log-opts=<base>..HEAD .`
- `human_review_paths`: os padrões do template mais `project.godot`, `addons/**`, `tools/**`, `docs/spec/**`, `GLOSSARY.md`, `docs/adr/**`.
- `.gitignore`: incluir `__pycache__/` (obrigatório; sem ele, o `kit` recusa rodar por causa de `kit/__pycache__/`). `changes/` não vai para o `.gitignore`.
- **Conflito de papéis**: o `CLAUDE.md` do gopher manda o Claude orquestrar e o AGY implementar. Solução a testar (escolha a mais simples que funcione e registre como defeito do kit se for geral): uma seção no topo do `CLAUDE.md` do gopher dizendo "dentro de uma mudança do kit, você é o escritor: edite o código e os testes da spec aprovada, não use `/vai`" (e ajuste/remova o hook `.claude/settings.json` se a correção geral em `agents.py` não entrar antes). Qualquer edição em `CLAUDE.md` ou `.claude/**` do gopher exige o Leo (está em `human_review_paths`): proponha no PR, não mescle.
- Pause o `/vai`: não o rode durante o ensaio.
Abra PR para a branch base escolhida (`develop` ou `ensaio/kit`) do gopher-3d e **pare para o Leo**.

## Passo 2. Três mudanças (só depois da renovação, segunda-feira, com o Leo)
Rode o laço (`python3 -m kit new/advance/approve`, como no imagin3d) em ordem crescente de ambiguidade:
- **2a**: uma correção pequena de lógica, escolhida pelo Leo ou do backlog.
- **2b**: issue **48**, Casal, Filhote e Herança (REP-*): toca vários arquivos, tem testes por ID de regra (na intenção para o `kit`, remover a restrição `Não pode mudar: tests/**`, pois `tests/test_family.gd` ainda não existe e o escritor do `kit` escreve os testes).
- **2c**: uma intenção **vaga de propósito, escrita pelo Leo**, para forçar perguntas na spec e reprovação. Se o gopher-3d se mostrar inviável, repita no imagin3d.
Orçamento: `max_cost_usd = 15` por mudança; confira a cota semanal antes de cada uma (a semanal estava em ~90% em 2026-12-17 e o kit só olha a janela de 5 h).

## Passo 3. Relatório
Compare com as issues E4 feitas pelo `/vai` (só referência). Registre em `docs/ensaios/gopher-3d.md`, seção **Resultado**: reprovações, perguntas na spec, defeitos do kit, custo, tempo, plataforma. Métricas ficam fora do M6.

## Perguntas em aberto para o Leo
- Confirma rodar o ensaio 100% no **WSL2 Ubuntu (pasta Linux `~/...`)** com `gdtoolkit 4.8.0` + `Godot 4.8-stable` Linux headless?
- Prefere usar **`ensaio/kit`** (branch isolada cortada de `develop`) ou **`develop`** direto como `base_branch` do ensaio no `gopher-3d`?
- Quer corrigir no `kit` (via PR no `harkness`) os dois defeitos reproduzidos no Passo 0 — `*.gd.uid` deixados no working tree pelos portões antes do `verify` e hooks de projeto em `.claude/settings.json` — ou contornar ambos apenas no branch do ensaio no Passo 1?
- Quer incluir `[prices."gemini-4-neon"]` (`3.0 / 15.0`, conforme a nota `kit-modelos-por-etapa.md`) no `ai-kit.toml` do ensaio ou manter `cost_unknown`?
- Qual correção de lógica pequena será a 2a e qual intenção vaga será a 2c.
