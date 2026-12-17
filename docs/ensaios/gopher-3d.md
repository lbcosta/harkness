# Ensaio do kit no gopher-3d: plano e passagem de bastão

> Escrito em 2026-12-17 pelo Claude, para o **Antigravity (AGY)** seguir sozinho. A cota do Claude do Leo está em ~1% e só renova na **segunda-feira**. Decisão: [ADR 0016](../adr/0016-ensaio-de-estresse-no-gopher-3d.md). Documentos e mensagens ao Leo em português.

## Regras que valem para quem continuar
- Leia `AGENTS.md` do harkness e o `CLAUDE.md` de cada repositório antes de mexer. O texto das regras vence este documento.
- Nunca faça push em `main` ou `develop`; sempre branch e PR. Merge em `main` do harkness só com aprovação do Leo.
- Nada de segredo em arquivo, log ou PR.
- Não gaste a cota do Claude: até segunda, **não rode `claude -p`** (o laço real, passo 2, fica para depois da renovação). Os passos 0 e 1 não usam IA paga.
- Dúvida sem evidência no repositório: pare e escreva a pergunta para o Leo no PR.

## Fatos conferidos (2026-12-17)
- **gopher-3d** (`lbcosta/gopher-3d`): Godot 4.8, GDScript, ~11,8 mil linhas em `src/` e `tests/`, 229 arquivos fora de `.git`. Base `develop` (Git Flow), PRs com merge commit, commits assinados pelo 1Password (se falhar com `failed to fill whole buffer`, repita uma vez). Roda só no Windows nativo (`C:\Users\leoba\gopher-3d`, PowerShell, `tools\*.cmd`); o `CLAUDE.md` diz para não usar WSL. CI em `windows-latest`.
- Comandos: `tools\testes.cmd` (todos; um arquivo: `-a tests/test_x.gd`; saída 100 = teste reprovado, 105 = erro de script), `tools\lint.cmd`, `tools\formato.cmd`.
- Processo próprio: `/vai` (Claude orquestra, `agy` implementa). Etapas E0–E4 fechadas; E5 aberta com as issues **48** (Casal, Filhote e Herança), **49** (família no Painel) e **50** (calibrar a população). O hook `guarda-git` (`.claude/hooks/guarda-git.ps1`) chama `powershell.exe` com `onFailure: block` em todo Bash/PowerShell.
- **kit** (`harkness/template/kit/`, Python 3.12 stdlib): os portões (`[gates] commands` em `ai-kit.toml`) são comandos de shell livres, então Godot não exige código novo. Config lida da branch base (`[merge] base_branch`). O `claude -p` do escritor usa `--setting-sources project`, logo **carrega o `.claude/settings.json` e o `CLAUDE.md` do projeto**: o hook do gopher e o papel de "orquestrador" do `CLAUDE.md` interferem.
- **Comparação**: imagin3d teve 4 mudanças (`changes/001`–`004` na `main` do imagin3d), todas de primeira. Use `changes/*/metrics.json` como referência de formato.

## Passo 0. Spike de plataforma (sem IA paga)
Objetivo: descobrir onde o kit roda para o gopher-3d.
1. No Windows nativo (Python 3.12 instalado?) e no WSL, no clone do harkness: `python -m unittest discover -s template` (ou o comando de testes do `template/kit/`; ver `README`/`negative_tests.py`) e os testes negativos. Registre o que falha por causa de caminho, `shell=True` (`cmd` x `sh`), `gh`, `git` ou assinatura.
2. Confira: `claude --version`, `agy --version`, `agy models` (partindo de `/mnt/c` se no WSL), `gh auth status`, `gitleaks version`, `godot` via `tools\godot.cmd --version`.
3. Decida e escreva, em seção **Resultado do passo 0** neste arquivo: onde o kit roda (Windows nativo ou WSL apontando para `C:\`), e a lista de correções necessárias.
4. Correções no `kit` vão por PR no harkness, com teste, e só com defeito reproduzido (ADR 0016).

## Passo 1. Instalar o kit num branch do gopher-3d (sem rodar o laço)
Branch `claude/instalar-kit` a partir de `develop`. Copie `template/kit/`, `route.toml`, `model-tiers.toml` e `ai-kit.toml` do harkness `main` (veja como foi no imagin3d: PR 2 e PR 12). Configure `ai-kit.toml`:
- `[merge] base_branch = "develop"`.
- `[gates] commands`: `lint` (`tools\lint.cmd`), `format` (`tools\formato.cmd`), `test` (`tools\testes.cmd`), `secrets` (`gitleaks git --no-banner --redact --log-opts=develop..HEAD .`). Os comandos precisam funcionar no shell onde o kit rodar (passo 0).
- `human_review_paths`: os padrões do template mais `project.godot`, `addons/**`, `tools/**`, `docs/spec/**`, `GLOSSARY.md`, `docs/adr/**`.
- `.gitignore`: `changes/` não, mas inclua `build/`-equivalentes do kit se existirem (veja o imagin3d).
- **Conflito de papéis**: o `CLAUDE.md` do gopher manda o Claude orquestrar. Solução a testar (escolha a mais simples que funcione e registre como defeito do kit se for geral): uma seção no topo do `CLAUDE.md` do gopher ou um arquivo lido só pelo kit dizendo "dentro de uma mudança do kit, você é o escritor: edite o código e os testes da spec aprovada, não use `/vai`". Qualquer edição em `CLAUDE.md` do gopher exige o Leo (está em `human_review_paths`): proponha no PR, não mescle.
- Pause o `/vai`: não o rode durante o ensaio.
Abra PR para `develop` do gopher-3d e **pare para o Leo**.

## Passo 2. Três mudanças (só depois da renovação, segunda-feira, com o Leo)
Rode o laço (`python -m kit new/advance/approve`, como no imagin3d) em ordem crescente de ambiguidade:
- **2a**: uma correção pequena de lógica, escolhida pelo Leo ou do backlog.
- **2b**: issue **48**, Casal, Filhote e Herança (REP-*): toca vários arquivos, tem testes por ID de regra.
- **2c**: uma intenção **vaga de propósito, escrita pelo Leo**, para forçar perguntas na spec e reprovação. Se o gopher-3d se mostrar inviável, repita no imagin3d.
Orçamento: `max_cost_usd = 15` por mudança; confira a cota semanal antes de cada uma (a semanal estava em ~90% em 2026-12-17 e o kit só olha a janela de 5 h).

## Passo 3. Relatório
Compare com as issues E4 feitas pelo `/vai` (só referência). Registre em `docs/ensaios/gopher-3d.md`, seção **Resultado**: reprovações, perguntas na spec, defeitos do kit, custo, tempo, plataforma. Métricas ficam fora do M6.

## Perguntas em aberto para o Leo
- Onde o kit roda (decide o passo 0).
- Como resolver o conflito entre o `CLAUDE.md` do gopher e o papel de escritor.
- Qual correção de lógica pequena será a 2a e qual intenção vaga será a 2c.
