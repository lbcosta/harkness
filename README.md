<p align="center">
  <img src="docs/assets/harkness-logo.png" alt="Logo do Harkness" width="200">
</p>

<h1 align="center">Harkness</h1>

<p align="center">
  Framework de governança de IA para desenvolver software com agentes, com o humano no controle da spec e um verificador de outro fornecedor em toda mudança.
</p>

---

O Harkness é o projeto de desenvolvimento do **ai-kit**, um repositório template para desenvolver software com agentes de IA. Este repositório guarda as decisões, a documentação do produto e o código do kit; o produto em si fica em [`template/`](template/) e, a partir do M3, será publicado por CI num repositório `ai-kit` à parte ([ADR 0001](docs/adr/0001-separar-governanca-de-dev-e-de-produto.md)).

## Como o laço funciona

O coração do ai-kit é o `kit`, um programa em Python só com a biblioteca padrão ([`template/kit/`](template/kit/)) que conduz cada mudança por um caminho fixo, de forma determinística ([ADR 0007](docs/adr/0007-programa-kit-orquestra-o-laco.md)):

```mermaid
flowchart LR
    I[Intenção] --> S[Spec<br/>agente]
    S --> A{Aprovação<br/>humana}
    A --> W[Escritor<br/>agente]
    W --> G[Portões<br/>locais]
    G -- falha --> W
    G --> V[Verificador<br/>independente]
    V -- achado objetivo --> W
    V --> M[Push, PR<br/>e merge]
```

- **Spec:** um agente escreve `changes/NNN/spec.md`, com os pontos do código que a mudança toca.
- **Aprovação:** uma pessoa aprova a spec com `kit approve NNN`; sem isso, nada é escrito ([ADR 0006](docs/adr/0006-humano-aprova-a-spec.md)).
- **Escritor e portões:** o agente escritor implementa, e os comandos de `ai-kit.toml` (build, testes, segredos) precisam passar.
- **Verificador:** um modelo de outra família, de preferência de outro fornecedor, revisa a mudança e só reprova por achado objetivo, no máximo duas vezes ([ADR 0002](docs/adr/0002-verificador-obrigatorio-de-outro-fornecedor.md), [ADR 0014](docs/adr/0014-verificador-bloqueia-por-achado-objetivo.md)).
- **Integração:** o `kit` faz push, abre o PR e faz o merge; para antes do merge quando a mudança toca governança, CI ou dependências ([ADR 0009](docs/adr/0009-parar-antes-do-merge-por-caminho.md), [ADR 0011](docs/adr/0011-isolamento-minimo-no-laco.md)).

Cada mudança grava suas métricas em `changes/NNN/metrics.json` ([ADR 0003](docs/adr/0003-medir-mudancas-reais-no-repositorio.md)). As etapas, os tiers de modelo e os limites ficam em [`template/route.toml`](template/route.toml); os provedores de cada papel e os portões, em [`template/ai-kit.toml`](template/ai-kit.toml); o modelo de cada provedor em cada tier, em [`template/model-tiers.toml`](template/model-tiers.toml) ([ADR 0015](docs/adr/0015-tiers-de-modelo-por-papel.md)).

```sh
python3 -m kit new "<intenção>"   # cria changes/NNN/ e a branch change/NNN
python3 -m kit advance NNN        # roda as próximas etapas
python3 -m kit approve NNN        # registra a aprovação humana da spec
```

## Estado

| Marco | Situação |
|---|---|
| Fase 0 · M0. Produto definido | Concluído |
| M1. Spikes das CLIs dos agentes | Fechado ([resultado](docs/sdlc/ai-kit/anexos/spikes-m1.md)) |
| M2. Uma mudança real pelo laço | Fechado em 2026-12-17: a câmera do [`lbcosta/imagin3d`](https://github.com/lbcosta/imagin3d), banco de prova do laço, foi da intenção ao merge pelo `kit` ([evidência](docs/sdlc/ai-kit/04-versao-em-homologacao.md)) |
| M3. Template publicável | A começar |

Os marcos seguintes estão no [roadmap](docs/roadmap.md).

## Onde está cada coisa

| Para saber | Leia |
|---|---|
| Regras para quem desenvolve o kit | [`AGENTS.md`](AGENTS.md) |
| Em que ordem as coisas são feitas | [Roadmap](docs/roadmap.md) |
| O que construir e como medir | [Dossiê do ai-kit](docs/sdlc/ai-kit/00-painel.md): [PRD](docs/sdlc/ai-kit/02-prd.md), [plano de medição](docs/sdlc/ai-kit/02-plano-de-medicao.md), [design técnico](docs/sdlc/ai-kit/03-decisao-tecnica.md) |
| Por que as decisões são assim | [ADRs](docs/adr/README.md) e a [Fase 0](docs/fase-0/README.md) |

## Estrutura

```
docs/        documentação do Harkness, em português
template/    o produto ai-kit, em inglês (ADR 0012): kit/, route.toml, ai-kit.toml
tests/       testes do kit, com modelos falsos e saídas reais gravadas das CLIs
```

## Testes

O CI ([`.github/workflows/kit.yml`](.github/workflows/kit.yml)) roda, com Python 3.12:

```sh
python -m unittest discover -s tests -t . -v          # testes do kit
cd template && python -m kit.negative_tests           # testes negativos (R31)
```
