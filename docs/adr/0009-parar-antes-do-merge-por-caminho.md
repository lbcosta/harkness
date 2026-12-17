# 0009. Parar antes do merge quando a mudança toca governança, CI ou dependências

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C19 (comparativo com o workflow do ai-kit-legacy, IDE-01); PRD R29, CA28. Complementa a [ADR 0006](0006-humano-aprova-a-spec.md).

## Contexto
Pela ADR 0006, o humano aprova a spec e, depois, nada mais o chama. Mas o escritor edita o mesmo repositório onde ficam o `kit`, a rota, os prompts e o CI: uma mudança aprovada pela spec pode alterar as próprias regras do laço e integrar sem que o Leo veja. O ai-kit-legacy tratava isso com escalonamento por caminho.

## Decisão
- Depois da verificação aprovada, o `kit` compara os arquivos do diff com a lista `[merge] human_review_paths` de `ai-kit.toml`. Se algum casa, a mudança não integra: o `kit` abre uma issue e espera `kit approve NNN`.
- A lista padrão cobre a governança e o laço (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `route.toml`, `ai-kit.toml`, `kit/`), os workflows de CI e os manifestos de dependência da stack.
- Outras categorias (auth, pagamentos, dados pessoais) entram como caminhos na mesma lista quando o produto as tiver. Não há outro mecanismo.

## Consequências
O Leo volta a ver código em mudanças sensíveis, ao custo de uma espera por mudança desse tipo. Uma lista larga demais o torna gargalo; estreita demais, a governança muda sem ele. A lista é revista nos postmortems.
