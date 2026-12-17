# 0007. Um programa determinístico orquestra o laço

- **Status:** aceito (2026-12-16, Leo, gate do [design técnico](../sdlc/ai-kit/03-decisao-tecnica.md)); nomes em inglês pela [ADR 0012](0012-ai-kit-em-ingles.md)
- **Origem:** design técnico do ai-kit; PRD R1, R6, R7, R19.

## Decisão
O laço de entrega é conduzido pelo programa `kit` (Python, só biblioteca padrão), que lê `rota.toml`, chama `claude -p` para spec e escrita e `agy -p` para verificação, roda os portões e grava estado e métricas. A sessão interativa do Claude Code pode chamar o `kit`, mas não decide a ordem das etapas.

## Alternativa rejeitada
Sessão do Claude Code orquestrando por skill, como no rpf e no oroboros: não garante R1, R6 e R7 e não mede o uso sem transcrição local.

## Risco
Repetir o orquestrador do ai-kit legado, que nunca rodou. Contido pela ADR 0005.
