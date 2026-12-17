# 0013. Sem teto de linhas para o kit

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** decisão do Leo em 2026-12-17, na revisão do design técnico. Substitui o último item da decisão da [ADR 0005](0005-provar-antes-de-adicionar.md).

## Contexto
A ADR 0005 previa um teto de linhas para o `kit`, checado no CI, com o valor no design técnico (800 linhas). O número foi proposto pelo Claude sem medição, apareceu ao Leo só como nota de um cartão de decisão, e as decisões C19–C47 colocaram o `kit` perto dele.

## Decisão
- O `kit` não tem teto de linhas no CI. O tamanho é medido e registrado no fim de cada marco.
- O único teto de linhas do ai-kit é o da instrução fixa (`AGENTS.md`), por R26.
- Continuam as outras travas da ADR 0005 contra o erro do ai-kit legado: o primeiro marco é uma mudança real pelo laço, e nada entra no `kit` sem um critério de aceite do PRD que o exija.

## Consequências
O crescimento do `kit` só aparece na medição de cada marco, e não barra o CI.
