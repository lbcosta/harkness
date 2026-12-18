# ADRs do Harkness

Decisões de arquitetura do projeto de desenvolvimento do kit e do produto ai-kit. Cada ADR tem status (`proposto`, `aceito`, `substituído por NNNN`) e cita a origem da decisão.

| # | Decisão | Status |
|---|---|---|
| [0001](0001-separar-governanca-de-dev-e-de-produto.md) | Separar a governança de desenvolvimento da do produto | aceito |
| [0002](0002-verificador-obrigatorio-de-outro-fornecedor.md) | Verificador obrigatório, de outro fornecedor | aceito |
| [0003](0003-medir-mudancas-reais-no-repositorio.md) | Medir as mudanças reais, no repositório | aceito |
| [0004](0004-claude-code-e-gemini-por-assinatura.md) | Claude Code e Gemini, por assinatura | aceito |
| [0005](0005-provar-antes-de-adicionar.md) | Provar antes de adicionar | aceito |
| [0006](0006-humano-aprova-a-spec.md) | O humano aprova a spec | aceito |
| [0007](0007-programa-kit-orquestra-o-laco.md) | Um programa determinístico orquestra o laço | aceito |
| [0008](0008-checar-adrs-contra-regras.md) | Checar ADRs contra as regras em vigor | aceito |
| [0009](0009-parar-antes-do-merge-por-caminho.md) | Parar antes do merge quando a mudança toca governança, CI ou dependências | aceito |
| [0010](0010-verificacao-do-reserva-espera-o-gemini.md) | Mudança verificada só pelo reserva espera a conferência do Gemini | aceito |
| [0011](0011-isolamento-minimo-no-laco.md) | Isolamento mínimo no laço do kit; só o kit faz push e merge | aceito |
| [0012](0012-ai-kit-em-ingles.md) | O ai-kit é escrito em inglês | aceito |
| [0013](0013-sem-teto-de-linhas-para-o-kit.md) | Sem teto de linhas para o kit | aceito |
| [0014](0014-verificador-bloqueia-por-achado-objetivo.md) | O verificador só bloqueia por achado objetivo, no máximo duas vezes | aceito |
| [0015](0015-tiers-de-modelo-por-papel.md) | Tier por papel, não modelo; tabela de tiers por provedor | aceito |
| [0016](0016-ensaio-de-estresse-no-gopher-3d.md) | Ensaio de estresse do kit no gopher-3d, antes do M3 | aceito |
| [0017](0017-adaptador-codex-por-assinatura.md) | Adaptador do Codex CLI (`openai`) por assinatura no `kit` | aceito |
