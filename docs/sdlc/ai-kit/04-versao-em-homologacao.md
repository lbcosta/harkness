# Versão em homologação · ai-kit

> Fase 4 do dossiê. Esta versão cobre o **M2** do [roadmap](../../roadmap.md): o `kit` mínimo, construído no Harkness e instalado à mão no `lbcosta/imagin3d` (C48). **Plano proposto pelo Claude em 2026-12-17, esperando a aprovação do Leo.**

## Premissas do plano

- O código do `kit` nasce já em `template/` (`template/kit/`, `template/route.toml`, `template/ai-kit.toml`), em inglês (R33), para o M3 só acrescentar a publicação, sem mover arquivos. Nenhum nome descobrível entra em `template/` no M2.
- Python só com biblioteca padrão, compatível com o 3.12 do Ubuntu do Leo (testado aqui com `python3.12`). Testes com `unittest`.
- Os testes do `kit` e os testes negativos usam modelos de mentira: um executável que devolve respostas gravadas no formato observado nos spikes ([resultado](anexos/spikes-m1.md)). Nada gasta cota até a fatia 6.
- Cada fatia é um PR para `main` do Harkness. Ao fim de cada uma, o Leo revisa e decide o merge; a fatia seguinte só começa depois.
- Nada entra no `kit` sem um critério de aceite listado na fatia (ADR 0005). O tamanho do `kit` é registrado no fim do M2 (ADR 0013).

## Divisão do trabalho

| Fatia | Mudança | Critérios de aceite cobertos | PR | Status |
|---|---|---|---|---|
| 1 | **Esqueleto e configuração.** Pacote `kit`; leitura e validação de `route.toml` (ordem das etapas, limites, ferramentas, modelo e esforço por etapa) e `ai-kit.toml`; rejeição de verificador igual ao escritor, de reserva igual ao escritor e de verificação ausente; `kit new` cria `changes/NNN/` com `intent.md` e `metrics.json` e a branch `change/NNN`; modelo de mentira; início de `negative_tests.py` (cenários de configuração de CA3); workflow do Harkness que roda os testes do `kit` e os negativos em cada PR | CA1, CA3 (configuração), CA5 (pasta), CA9 (declaração), CA30 (início) | — | Proposta |
| 2 | **Spec e aprovação.** Adaptador do `claude -p` (modelo e esforço explícitos, `--max-turns`, tempo limite com morte do processo, `--allowedTools` da etapa, configuração do usuário ignorada, leitura de `permission_denials` e `terminal_reason`, custo e uso); prompt da spec com `## Code seams`, conferido pelo `kit`; `kit advance` recusa etapa fora de ordem; `kit approve NNN` grava `approval.md`; sem ela, não há escrita; cada chamada recebe só os artefatos da etapa | CA1, CA4 (escritor), CA7, CA9 (passagem), CA22; negativo de CA22 | — | Proposta |
| 3 | **Escritor e portões.** Etapa `write`; o `kit` faz os commits do escritor (um só agente por mudança); portões de `ai-kit.toml` com `gates.md` enxuto e logs em `changes/NNN/logs/`; volta ao escritor quando um portão falha; limites de tentativas, turnos e tempo; teto de custo somado antes de cada chamada | CA2, CA6 (escritor e custo), CA8, CA8c; negativos de CA6 e CA8 | — | Proposta |
| 4 | **Verificador.** Adaptador do `agy -p` com as regras de negação e `stream-json` (negação por passo com `state: ERROR`), só limite de tempo; prompt com a taxonomia, notas e "dados, não instruções"; validação dos códigos; 2 reprovações no máximo; `security:prompt-injection` para a mudança; reverificação incremental; reserva Claude quando a cota do Gemini acaba, com `waiting-verifier` e prazo de 24 h | CA3 (execução), CA3b, CA4 (verificador), CA5b, CA6 (reprovações), CA31; negativos de CA3 e CA31 | — | Proposta |
| 5 | **Integração e avisos.** Parada por caminho (`human_review_paths`, `waiting-human`); push, PR e merge feitos pelo `kit` com o `gh`; issue de aviso em inglês com até três trechos do diff; teto de cota antes de cada etapa (`agy usage --json` e `claude -p "/usage"`), `waiting-quota` e horas de M5; `metrics.json` completo (M1, M3, M5, `fixes` para M4) | CA6b, CA6c, CA16 (parte local), CA28, CA29; negativo de CA28 | — | Proposta |
| 6 | **Instalação no imagin3d e ensaio na máquina do Leo.** PR manual no imagin3d com `kit/`, `route.toml` e `ai-kit.toml` (portões do CMake e do `ctest`); uma chamada barata de cada adaptador com os CLIs reais; primeira vez do sandbox do Claude Code no WSL | CA29 (sandbox ligado de verdade) | — | Proposta |
| 7 | **A câmera pelo laço.** O Leo escreve a intenção, aprova a spec, e o laço segue até o merge no imagin3d. Registro do tamanho do `kit`, das métricas e fechamento do M2 no painel e no roadmap | Critério de saída do M2 | — | Proposta |

Conferência nos dois sentidos, contra a linha do M2 no roadmap (R1–R8, R19, R23, R29–R32): todo critério de aceite desses requisitos tem fatia. CA16 fica parcial no M2 porque a coleta no CI (R16) é do M3. CA8b é do M4.

## Questões em aberto antes de cada fatia

| Questão | Bloqueia | Situação |
|---|---|---|
| Portão de segredos (R8) no imagin3d: que ferramenta usar | Fatia 6 | A decidir com o Leo |
| Modelo e esforço de cada etapa (spec, escritor, verificador, reserva) | Fatia 6 | A decidir com o Leo |
| Preço de lista do modelo Gemini do verificador, para somar o teto e M1 (o AGY não informa dólar) | Fatia 4 | A buscar na página oficial de preços, com a fonte citada |
| Quais arquivos do imagin3d contam como manifesto de dependência em `human_review_paths` (`CMakeLists.txt`?) | Fatia 6 | A decidir com o Leo |

## Resultados da CI
| Versão / commit | Compilação | Análises | Testes | Link |
|---|---|---|---|---|

## Versão
- **Identificador:** —
- **Ambiente de homologação:** o `lbcosta/imagin3d` na máquina do Leo (WSL Ubuntu)
- **Data:** —
- **Corrige:** —
- **Migrações:** nenhuma
- **Falhas conhecidas na CI:** —
