# Registros de decisão de arquitetura (ADR)

Esta pasta registra as decisões de arquitetura que valem para o projeto todo: o que foi decidido, por quê, quais alternativas foram descartadas e o que se aceitou como consequência.

Decisões que valem só para uma funcionalidade ficam no `research.md` da spec correspondente, em `specs/`. Quando uma delas passa a orientar o projeto inteiro, ela vira um ADR, com um link para a origem.

## Índice

| Nº | Decisão | Status |
| --- | --- | --- |
| [0001](0001-numeros-do-pandas-e-llm-so-interpreta.md) | Os números do relatório vêm do código, e o LLM só interpreta | Aceita |
| [0002](0002-llm-local-com-ollama.md) | LLM local com Ollama | Substituída por 0006 |
| [0003](0003-postgresql-como-fonte-da-verdade.md) | PostgreSQL como fonte da verdade, com RLS e acesso direto pelo backend | Aceita |
| [0004](0004-ingestao-por-upsert-sem-remocao.md) | Ingestão por upsert, sem remover produtos | Aceita |
| [0005](0005-painel-estatico-sem-framework.md) | Painel estático em JavaScript puro, com regras no Python | Aceita |
| [0006](0006-provedor-de-llm-configuravel.md) | Provedor de LLM configurável, com o Ollama como padrão | Aceita |

## Como escrever um ADR

1. Copie o [modelo](template.md) para `NNNN-titulo-curto.md`, com o próximo número livre.
2. Preencha as seções. Seja breve: o objetivo é que alguém entenda a decisão em poucos minutos.
3. Acrescente a linha no índice acima.
4. Um ADR aceito não é reescrito. Se a decisão mudar, crie um ADR novo e marque o antigo como "Substituída por NNNN".
