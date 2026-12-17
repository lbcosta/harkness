# 0012. O ai-kit é escrito em inglês

- **Status:** aceito (2026-12-17, Leo)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C38 (IDE-20), decidido pelo Leo em 2026-12-16 contra a recomendação de decidir antes do M3; PRD R33, CA32.

## Contexto
O PRD não dizia em que idioma o ai-kit escreve, e o design técnico usava nomes em português (`rota.toml`, `mudancas/`, `kit aprovar`). O ai-kit-legacy era todo em inglês, e o M8 prevê abrir o projeto para outros.

## Decisão
- Tudo que vai para o produto é em inglês: governança, prompts, artefatos, nomes de arquivo e pasta, chaves de configuração, comandos e estados do `kit`, códigos de achado e as issues que o `kit` abre.
- O Harkness, que desenvolve o kit, continua em português (documentos, ADRs, `PUBLICAR.toml`).
- Os nomes em português citados nas ADRs 0003, 0006 e 0007 (`mudancas/NNN/metricas.json`, `kit aprovar`, `rota.toml`) passam a `changes/NNN/metrics.json`, `kit approve` e `route.toml`; a decisão delas não muda.

## Consequências
Os nomes do design técnico foram trocados antes de qualquer implementação, sem migração. Conversa com o Leo segue em português.
