# Data Insights Pipeline Constitution

## Core Principles

### I. Simplicidade e Modularidade por Etapa

- O projeto MUST usar Python 3.11 ou superior.
- O código MUST ficar em `src/`, organizado por etapa do pipeline: ingestão (`ingest`),
  transformação (`transform`), análise (`analyze`) e API (`api`). Módulos de apoio
  compartilhados (por exemplo, `config` e `db`) são permitidos.
- Cada etapa MUST ser executável e testável de forma isolada, sem depender de efeitos
  colaterais de outra etapa além dos dados persistidos.
- Novas abstrações, camadas ou dependências MUST ser justificadas por uma necessidade
  concreta; a solução mais simples que atende ao requisito tem preferência.

**Justificativa:** etapas pequenas e independentes facilitam a depuração, os testes e a
substituição de componentes (como já ocorreu com o provedor de LLM).

### II. PostgreSQL como Fonte da Verdade

- O PostgreSQL (Supabase ou instância local) MUST ser a fonte da verdade para produtos,
  métricas consultadas e relatórios. Arquivos em `data/raw/` são apenas cópias auxiliares.
- Toda mudança de esquema MUST ser registrada em `sql/schema.sql`.
- O esquema MUST ser idempotente: aplicá-lo várias vezes sobre um banco existente não pode
  falhar nem perder dados (`CREATE ... IF NOT EXISTS`, `ALTER ... IF NOT EXISTS` ou
  equivalentes).
- A ingestão MUST gravar com upsert pelo ID da fonte; reexecutar uma importação não pode
  duplicar registros.

**Justificativa:** um único repositório de dados confiável e um esquema reaplicável tornam
o pipeline seguro de reexecutar em qualquer ambiente.

### III. Métricas Determinísticas e LLM Restrito

- As métricas MUST ser calculadas com Pandas de forma determinística: a mesma entrada
  MUST produzir a mesma saída, incluindo arredondamento e critérios de desempate explícitos.
- O LLM MUST receber apenas o resumo de métricas já calculado e atuar somente como
  intérprete desse resumo.
- O LLM MUST NOT calcular métricas nem introduzir dados que não estejam no resumo; o prompt
  MUST restringi-lo aos dados disponíveis no catálogo (preços e avaliações).

**Justificativa:** números reproduzíveis são auditáveis; restringir o LLM evita que
relatórios apresentem dados inventados como fatos.

### IV. Português do Brasil

- Relatórios gerados, documentação (README e docs) e textos da interface (painel e
  mensagens da API voltadas ao usuário) MUST estar em português do Brasil.
- Prompts do LLM MUST solicitar a resposta em português do Brasil.

**Justificativa:** o público do projeto é lusófono; consistência de idioma evita relatórios
e telas mistos.

### V. Segredos e Conexão Segura

- Segredos (senhas, URIs de banco, chaves de API) MUST ser lidos apenas de variáveis de
  ambiente carregadas do `.env`.
- O `.env` MUST NOT ser versionado; `.env.example` MUST listar todas as variáveis com
  valores fictícios ou vazios.
- Segredos MUST NOT aparecer em código, logs, mensagens de erro ou respostas da API.
- Quando `DATABASE_URL` for usada, a conexão MUST exigir TLS.

**Justificativa:** o banco pode estar exposto na internet (Supabase); vazamento de
credenciais ou tráfego sem criptografia compromete os dados.

### VI. Funcionamento sem LLM

- O painel e a API MUST continuar funcionando com o LLM desligado ou indisponível: listagem
  de produtos, métricas e consulta de relatórios já salvos.
- Apenas a geração de novos relatórios pode depender do LLM, e sua falha MUST retornar um
  erro claro em português sem derrubar a aplicação nem gravar relatório incompleto.

**Justificativa:** o LLM é um componente externo e instável; o valor principal (dados e
métricas) não pode depender dele.

### VII. Testes e Documentação

- Toda funcionalidade nova MUST incluir testes automatizados que cubram o comportamento
  adicionado.
- Toda funcionalidade nova ou mudança de comportamento visível MUST atualizar o README
  (configuração, variáveis, métricas ou uso, conforme o caso).
- Testes MUST NOT depender do LLM real nem de serviços externos; usar dublês ou dados fixos.
- Exceção para o painel estático (HTML, CSS e JavaScript servidos pelo FastAPI): enquanto o
  projeto não tiver ferramenta de teste de front-end, o comportamento do painel MAY ser
  validado por um roteiro manual no `quickstart.md` da funcionalidade, desde que:
  - a regra de negócio (ordenação, filtros com regra, cálculos) fique no Python e tenha teste
    automatizado; o JavaScript apenas apresenta e encaminha dados;
  - o roteiro liste passos e resultados esperados verificáveis;
  - o roteiro seja executado antes de concluir a mudança.
- Adicionar uma ferramenta de teste de front-end continua sujeito ao princípio I e MUST ser
  justificado por uma necessidade concreta.

**Justificativa:** testes protegem o determinismo das métricas, e o README é a principal
porta de entrada do projeto. Manter a regra de negócio no Python preserva a cobertura
automatizada onde o risco é maior, sem exigir uma cadeia de ferramentas de front-end para um
painel pequeno e sem build.

### VIII. Conventional Commits

- Mensagens de commit MUST seguir o padrão Conventional Commits
  (`tipo(escopo opcional): descrição`), com tipos como `feat`, `fix`, `docs`, `refactor`,
  `test` e `chore`.
- Mudanças incompatíveis MUST ser sinalizadas com `!` ou rodapé `BREAKING CHANGE:`.

**Justificativa:** um histórico padronizado facilita revisão, changelog e versionamento.

## Restrições Técnicas

- Linguagem: Python 3.11+; dependências declaradas em `requirements.txt`.
- Dados: PostgreSQL (Supabase ou local); esquema único em `sql/schema.sql`.
- Processamento: Pandas para métricas.
- API e painel: FastAPI servindo a API e os arquivos estáticos do painel.
- LLM: provedor intercambiável, acessado apenas pela etapa de análise e configurado via
  variáveis de ambiente.

## Fluxo de Desenvolvimento

- Antes de concluir uma mudança, verificar: testes passando, README atualizado, esquema
  idempotente (se alterado), ausência de segredos no diff e funcionamento com o LLM
  desligado (se a mudança tocar a API ou o painel).
- Se a mudança tocar o painel, o roteiro manual do `quickstart.md` da funcionalidade MUST ser
  executado e seus resultados conferidos antes de concluir a mudança.
- Planos e especificações do Spec Kit MUST incluir uma verificação de conformidade com
  esta constituição; desvios MUST ser justificados por escrito no plano.

## Governance

- Esta constituição prevalece sobre outras práticas do projeto em caso de conflito.
- Emendas MUST ser feitas por alteração deste arquivo, com Sync Impact Report, atualização
  da versão e da data de última emenda, em commit próprio no padrão Conventional Commits.
- Versionamento semântico da constituição: MAJOR para remoção ou redefinição incompatível
  de princípios; MINOR para novo princípio ou seção, ou ampliação relevante de orientação;
  PATCH para esclarecimentos e correções de redação.
- Toda revisão de código e todo plano de funcionalidade MUST verificar a conformidade com
  os princípios acima.

**Version**: 1.1.0 | **Ratified**: 2026-12-23 | **Last Amended**: 2026-12-23
