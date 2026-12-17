# Amostras de saída das CLIs

Saídas reais capturadas diretamente das CLIs `claude` e `agy`, usadas pelos testes de contrato em `tests/kit/test_cli_contract.py`.

- **Versões capturadas:** Claude Code 2.1.347 (`claude-ok.jsonl`, `claude-denied.jsonl`) e AGY 1.6.0 (`agy-ok.jsonl`, `agy-denied.jsonl`, `agy-usage.json`).
- **Sanitização:** foram removidos ou substituídos IDs, caminhos locais, a lista de ferramentas da máquina, assinaturas de thinking (`signature`) e a validade do login.
- **Quando recapturar:** ao atualizar a versão de uma das CLIs ou quando um ensaio real falhar por mudança no formato de saída.
