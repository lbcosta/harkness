# 0004. Claude Code e Gemini, por assinatura

- **Status:** aceito (2026-12-16, Leo: C8, C9, C15)
- **Origem:** [reconciliação](../fase-0/04-reconciliacao.md) C8, C9, C15; questão em aberto 3 de `decisoes.md`.

## Decisão
- Harness do MVP: Claude Code. O Gemini é chamado pelo AGY (Antigravity CLI) e consome a cota da assinatura Google do Leo. O Leo conferiu que os termos permitem esse uso.
- Sem chave de API. Por isso nenhum agente roda no CI do GitHub: o CI gerado só roda o que é determinístico.
- Modelos abertos, outros harnesses e outros fornecedores entram num marco distante, logo antes de abrir o projeto para outros usuários.

## Consequências
O laço roda na máquina do Leo. A parte de agente da varredura de segurança (R15) também roda localmente. Se os termos de algum fornecedor mudarem, esta decisão volta a ser aberta.
