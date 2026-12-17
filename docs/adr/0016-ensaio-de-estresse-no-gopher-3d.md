# 0016. Ensaio de estresse do kit no gopher-3d, antes do M3

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** pedido do Leo na thread "Testar o kit no gopher-3d" (2026-12-17). Complementa a [0005](0005-provar-antes-de-adicionar.md); não muda o PRD.

## Contexto
O M2 rodou a primeira mudança no `lbcosta/imagin3d` (PR 4) e o pós-M2 rodou mais três mudanças (PRs 7, 9 e 11), todas aprovadas de primeira, sem reprovação e sem reserva acionado. As intenções eram prescritivas, então o laço não foi estressado. O PRD põe "adoção em projeto existente" fora de escopo (M8). O `lbcosta/gopher-3d` (Godot 4.8, GDScript, 11.770 linhas em `src/` e `tests/`, 229 arquivos rastreados fora de `addons/`, testes gdUnit4, processo próprio `/vai` em Windows nativo por causa do harness 3D com GPU, embora a lógica e o gdUnit4 rodem headless em Linux/WSL) é mais complexo.

## Decisão
- Rodar o kit no gopher-3d como **ensaio de estresse**, antes do M3, como o imagin3d foi no M2 ([C48](../fase-0/04-reconciliacao.md)).
- As métricas do ensaio **ficam fora da comparação do M6** e fora dos 30 PRs do M5.
- O ensaio não adiciona requisito ao PRD nem entra no kit nada que um critério de aceite não exija (ADR 0005). Correções que ele provocar no `kit` só entram com defeito reproduzido.
- No gopher-3d, o ensaio usa um branch e deixa o `/vai` pausado; a E5 (issues 48 a 50) é o material.
- Plano e passos em [docs/ensaios/gopher-3d.md](../ensaios/gopher-3d.md).

## Consequências
O ensaio mede o que o imagin3d não mediu: ambiguidade real, reprovação, plataforma (Windows nativo vs WSL/Linux) e conflito com a governança existente do projeto (`CLAUDE.md` e hooks em `.claude/settings.json`). A alternativa mais barata (repetir no imagin3d com intenções vagas) fica como o passo 2c do plano se o gopher-3d se mostrar inviável.
