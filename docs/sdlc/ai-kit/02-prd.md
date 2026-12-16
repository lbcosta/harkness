# PRD com requisitos e critérios de aceite · ai-kit

> Rascunho de 2026-12-16, em construção. Requisitos e critérios de aceite entram depois que o Leo escolher o recorte do MVP.

**Hipótese de origem:** [Hipótese priorizada](01-hipotese-priorizada.md)

## Objetivo

Um dev solo começa um produto novo a partir do template ai-kit e leva esse produto pelo ciclo de vida com agentes de IA executando a maior parte do trabalho, **sem que o custo por mudança entregue e a taxa de mudanças com falha cresçam com o projeto**. O resultado é medido desde a primeira mudança e comparado com o rpf-project e o oroboros ([plano de medição](02-plano-de-medicao.md)).

O produto tem três partes, definidas pelo Leo:

1. governança de IA reutilizável, que outros projetos adotam como está;
2. um programa que gera os arquivos de CI do projeto;
3. uma skill que gera a governança específica do projeto.

## Escopo

### Atende nesta versão
- **Usuários:** um dev solo (o Leo) começando um produto novo.
- **Jornadas:** a definir pelo recorte do MVP (ver abaixo).
- **Situações:** a definir pelo recorte do MVP.

### Recorte do MVP (proposta, aguarda o Leo)

O ai-kit governa o ciclo de vida inteiro do produto. As etapas que o brainstorm cita são: validar o problema; definir; construir; verificar (qualidade e segurança); liberar e operar em produção; gerenciar dependências e dívida técnica; conseguir usuários.

| Opção | O que o MVP automatiza | O que o MVP entrega só como roteiro (artefato, template ou skill guiada) |
|---|---|---|
| A. Tudo automatizado | todas as etapas | — |
| B. Automatiza o laço de entrega (recomendada) | construir → verificar → integrar, a varredura de segurança agendada e a medição | validar o problema, definir, liberar, operar, dependências e dívida, conseguir usuários |
| C. Só desenvolvimento | construir → verificar → integrar e a medição | nada; as outras etapas ficam para a v2 |

### Fora de escopo (fica para depois)
- Times (mais de um humano no mesmo repositório).
- O que o recorte escolhido deixar de fora.

## Requisitos
A escrever depois do recorte.

## Restrições
- **Acessibilidade:** a avaliar. O ai-kit não tem interface própria; vale para a documentação e para as mensagens das ferramentas.
- **Privacidade:** a avaliar. A medição lê transcrições ou registros de sessão, que podem conter código e dados do projeto.
- **Desempenho:** a avaliar. A governança não pode, ela mesma, ser a causa de custo alto (é parte do problema da hipótese).
- **Outras:** a definir.

## Critérios de aceite
A escrever depois dos requisitos.

## Experiência
- **Fluxo ou protótipo:** a definir.
- **Estados de erro:** a definir.

## Questões em aberto
- Recorte do MVP (A, B ou C).
- Metas e período do plano de medição.
- Perguntas do brainstorm que pertencem ao design técnico (fase 3): spec-driven development, Git Flow, subagentes, hooks, modo headless, elephant-goldfish-model.

## Aprovação
- **Data e quem aprovou:** a definir
