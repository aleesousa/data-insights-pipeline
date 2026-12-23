# Data Insights Pipeline com IA

[![CI](https://github.com/aleesousa/data-insights-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/aleesousa/data-insights-pipeline/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-green)](LICENSE)

Pipeline em Python que importa o catálogo da Fake Store API para o PostgreSQL, calcula métricas com Pandas e gera relatórios em português do Brasil com um LLM: um modelo local no Ollama, por padrão, ou qualquer API compatível com a da OpenAI, como o Groq. Um painel web servido pelo FastAPI permite explorar os produtos por categoria, acompanhar as métricas e consultar relatórios anteriores.

## Destaques

- **Números que não vêm do modelo.** Todo número, ranking e comparação do relatório é calculado pelo Pandas. O LLM só interpreta os achados prontos.
- **Validação contra alucinação.** O texto do modelo é rejeitado se citar números que não estão nos achados ou falar de vendas e receita, dados que o catálogo não tem. Um texto rejeitado é gerado de novo, e nada inválido é salvo.
- **Provedor de LLM configurável.** Ollama local por padrão, ou qualquer API compatível com a da OpenAI (Groq, OpenAI, OpenRouter), trocando só variáveis de ambiente.
- **Pronto para rodar.** Um `docker compose up` sobe o PostgreSQL com o esquema aplicado e a API com o painel.
- **Qualidade verificada.** Testes de unidade e de rota, lint com ruff e CI no GitHub Actions em Python 3.11 e 3.12, além de um teste do Docker Compose.
- **Decisões documentadas.** Os ADRs em [docs/adr](docs/adr/README.md) registram as alternativas descartadas e as consequências aceitas.

## Como funciona

```text
Fake Store API → Ingestão → PostgreSQL (products)
                                 │
                                 ├─→ FastAPI → Painel de produtos
                                 │
                                 └─→ Pandas → Métricas → Painel de insights
                                                 │
                                                 └─→ LLM → PostgreSQL (insight_reports)
                                                                     │
                                                                     └─→ Histórico no painel
```

1. **Ingestão.** Baixa o catálogo, grava a resposta em `data/raw/products.json` e insere ou atualiza cada produto pelo ID da fonte. Produtos ausentes em uma importação posterior permanecem no banco.
2. **Transformação.** Calcula as métricas com base nos produtos armazenados no PostgreSQL. A execução da transformação por script e a geração de relatórios também gravam o resumo em `data/raw/summary.json`.
3. **Análise.** Monta o relatório em duas partes. Os **Principais Achados** são escritos pelo código a partir das métricas, então todo número, ranking e comparação do relatório vem do Pandas. O LLM recebe só esses achados e escreve o resumo, os alertas e as recomendações, em JSON com formato fixo. O texto do modelo é validado antes de ser salvo no PostgreSQL. Cada geração bem-sucedida cria uma entrada com ID e data de criação.

   A validação rejeita textos do modelo com números que não aparecem nos achados (algarismos em nomes de produtos são ignorados) ou com menções a vendas, receita, faturamento ou demanda. Um texto rejeitado é gerado de novo uma vez. Se a segunda tentativa também falhar, nada é salvo e a API responde HTTP 502 com os problemas encontrados. A validação não detecta interpretações erradas escritas sem números, como atribuir a uma categoria um fato que vale para o catálogo inteiro.
4. **Consulta.** O FastAPI serve a API e os arquivos do painel. As métricas refletem o catálogo atual, enquanto cada relatório registra a análise feita no momento em que foi gerado.

O cálculo de cada métrica está descrito em [docs/metricas.md](docs/metricas.md).

## Início rápido com Docker

Com o [Docker](https://docs.docker.com/get-started/get-docker/) instalado, um comando sobe o PostgreSQL, já com o esquema aplicado, e o painel:

```bash
docker compose up --build
```

Abra o [painel](http://127.0.0.1:8000) e clique em **Sincronizar catálogo**. Para gerar relatórios, a API usa por padrão o Ollama instalado no seu computador (`http://host.docker.internal:11434`). Siga o passo [3. Escolha o provedor de LLM](#3-escolha-o-provedor-de-llm) para instalar o modelo ou configurar uma API hospedada, que dispensa o Ollama. No Linux, o Ollama escuta só em `127.0.0.1` por padrão; inicie-o com `OLLAMA_HOST=0.0.0.0` para que o container consiga acessá-lo. No Docker Desktop (Windows e macOS) isso não é necessário.

Para rodar o Ollama também em container, defina `OLLAMA_URL_DOCKER=http://ollama:11434` no `.env` e use o perfil `ollama`:

```bash
docker compose --profile ollama up --build
docker compose exec ollama ollama pull qwen3:8b
```

Sem GPU no container, o modelo roda na CPU e a geração fica bem mais lenta. O [compose.yaml](compose.yaml) traz comentado o trecho que libera a GPU NVIDIA, que exige o [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).

O PostgreSQL do compose fica em `127.0.0.1:5433`, para não conflitar com uma instalação local na porta 5432. Os dados ficam no volume `pgdata`. O esquema só é aplicado quando esse volume é criado; `docker compose down --volumes` apaga o banco e recomeça do zero. As portas podem ser trocadas com `API_PORT` e `POSTGRES_PORT`, e a senha com `POSTGRES_PASSWORD`, no `.env`. O compose ignora o `DATABASE_URL` do `.env` e sempre usa o banco do container.

## Configuração sem Docker

Você precisa de Python 3.11 ou superior, acesso à fonte de produtos e um banco PostgreSQL local ou no Supabase. Para gerar novos relatórios, é preciso o Ollama com um modelo instalado ou a chave de uma API compatível com a da OpenAI. Produtos, métricas e relatórios já salvos podem ser consultados sem nenhum dos dois.

### 1. Prepare o ambiente Python

```bash
git clone https://github.com/aleesousa/data-insights-pipeline.git
cd data-insights-pipeline

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Se já tiver o repositório, execute os comandos a partir da criação do ambiente virtual. Os comandos usam um shell compatível com Bash ou Zsh.

### 2. Configure o PostgreSQL

**Supabase.** No projeto Supabase, abra **Connect**, copie a URI do **Session pooler** e configure `DATABASE_URL` no `.env`. Substitua o marcador pela senha do banco e codifique caracteres especiais da senha para uso na URI. Execute o conteúdo de [sql/schema.sql](sql/schema.sql) no **SQL Editor**. Ao usar `DATABASE_URL`, o aplicativo exige TLS por padrão. [Documentação de conexão ao PostgreSQL do Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres)

**PostgreSQL local.** Deixe `DATABASE_URL` em branco e preencha as variáveis `DB_*`. Com o servidor ativo e o usuário `postgres` disponível, os comandos abaixo criam o banco padrão e aplicam o esquema. Se o banco já existir, execute apenas o segundo comando. Ajuste o host, a porta, o usuário e o nome do banco conforme o seu `.env`.

```bash
psql -h localhost -p 5432 -U postgres -d postgres -c 'CREATE DATABASE dados;'
psql -h localhost -p 5432 -U postgres -d dados -v ON_ERROR_STOP=1 -f sql/schema.sql
```

O esquema cria `products` para armazenar o catálogo e `insight_reports` para guardar o histórico. Use no aplicativo a conexão do usuário que criou as tabelas, pois o esquema ativa a segurança em nível de linha (RLS) e o backend acessa o PostgreSQL diretamente. Importe o catálogo para preencher `products`.

#### Variáveis de ambiente

Edite o arquivo `.env` criado a partir de [.env.example](.env.example). Mantenha as credenciais nesse arquivo, que é ignorado pelo Git.

| Variável | Padrão | Uso |
| --- | --- | --- |
| `DATABASE_URL` | Vazio | URI do PostgreSQL. Quando preenchida, tem precedência sobre as variáveis `DB_*`. |
| `DB_NAME` | `dados` | Nome do banco na configuração local. |
| `DB_USER` | `postgres` | Usuário do PostgreSQL. |
| `DB_PASSWORD` | Vazio | Senha do usuário do PostgreSQL. |
| `DB_HOST` | `localhost` | Host do PostgreSQL. |
| `DB_PORT` | `5432` | Porta do PostgreSQL. |
| `API_URL` | `https://fakestoreapi.com/products` | Endpoint que retorna o catálogo em JSON no formato da Fake Store. |
| `LLM_PROVIDER` | `ollama` | Provedor do LLM: `ollama` (modelo local) ou `openai` (API hospedada compatível com a da OpenAI). |
| `OLLAMA_MODEL` | `qwen3:8b` | Nome do modelo instalado no Ollama. Precisa aceitar saída em JSON estruturado e respeitar `think: false`. |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Endereço do Ollama quando a API roda fora do Docker. |
| `OLLAMA_URL_DOCKER` | `http://host.docker.internal:11434` | Endereço do Ollama visto de dentro do container da API. Use `http://ollama:11434` com o perfil `ollama`. |
| `LLM_API_URL` | `https://api.groq.com/openai/v1` | Endereço base da API compatível com a da OpenAI. Precisa usar HTTPS, exceto em endereços locais. |
| `LLM_API_KEY` | Vazio | Chave da API. Obrigatória com `LLM_PROVIDER=openai`. |
| `LLM_MODEL` | Vazio | Modelo da API. Obrigatório com `LLM_PROVIDER=openai`. |

### 3. Escolha o provedor de LLM

O provedor é definido por `LLM_PROVIDER`. Só a geração de relatórios depende dele, e um provedor mal configurado não impede o restante do painel de funcionar.

#### Ollama (padrão)

Abra o aplicativo Ollama ou execute `ollama serve` em um terminal se o serviço ainda estiver parado. Em outro terminal, baixe o modelo padrão. [Download do Ollama](https://ollama.com/download)

```bash
ollama pull qwen3:8b
```

O backend envia os pedidos de geração para `/api/chat` no endereço de `OLLAMA_URL`, que por padrão é `http://127.0.0.1:11434`. Para usar outro modelo local, baixe-o com `ollama pull` e ajuste `OLLAMA_MODEL` antes de iniciar o servidor.

O `qwen3:8b` foi escolhido numa comparação com o mesmo catálogo: todos os seus textos passaram na validação, contra metade dos textos do `qwen2.5:3b`, com cerca de 6 s por relatório numa RTX 3060 de 12 GB. Modelos menores funcionam, mas são rejeitados com mais frequência. Há variantes que sempre raciocinam, como o `qwen3:4b` instalado nos testes, que ignoram `think: false` e não servem.

#### API compatível com a da OpenAI

Com `LLM_PROVIDER=openai`, o backend envia os pedidos para `/chat/completions` em `LLM_API_URL`, no formato da API da OpenAI. Esse formato é aceito por Groq, OpenAI, OpenRouter e outros, e também por servidores locais como o LM Studio. É a opção para rodar o projeto sem GPU ou publicá-lo num servidor. O padrão é o Groq, que tem um plano gratuito:

```bash
LLM_PROVIDER=openai
LLM_API_KEY=sua-chave
LLM_MODEL=nome-do-modelo
```

Escolha o modelo na lista do provedor ([modelos do Groq](https://console.groq.com/docs/models)). Para outro provedor, ajuste também `LLM_API_URL`, por exemplo `https://api.openai.com/v1` ou `https://openrouter.ai/api/v1`.

O pedido usa `response_format: {"type": "json_object"}`, aceito pela maioria dos provedores, e o formato da resposta é conferido pelo código. Os números e os termos proibidos passam pela mesma validação do Ollama. A chave vai só no cabeçalho `Authorization` e nunca aparece em logs nem nas mensagens de erro. Os pedidos não seguem redirecionamentos, para que a chave não seja enviada a outro endereço.

## Uso pelo painel

Inicie o servidor a partir da raiz do projeto, com o ambiente virtual ativo.

```bash
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000 --workers 1
```

1. Abra o [painel Data Insights](http://127.0.0.1:8000). Na área **Produtos**, clique em **Sincronizar catálogo** para fazer a primeira importação.
2. Escolha uma categoria no menu lateral ou na lista **Categoria**. Cada categoria tem uma página própria, com endereço como `http://127.0.0.1:8000/#produtos/electronics`, que pode ser salvo, compartilhado e navegado com voltar e avançar. **Todas as categorias** (`#produtos`) exibe o catálogo inteiro, e um endereço de categoria inexistente volta para essa página com um aviso.
3. Em todas as páginas, os produtos aparecem do mais bem avaliado para o menos avaliado: nota decrescente, depois mais avaliações e depois menor ID. Produtos sem nota ficam por último. A busca pelo título filtra dentro da categoria aberta e mantém essa ordem. Os cartões exibem imagem, preço, nota e quantidade de avaliações quando há nota disponível.
4. Abra a **Visão geral** para consultar os totais, o preço médio, a distribuição por categoria e os produtos mais bem avaliados. As métricas abrangem todo o catálogo, independentemente da categoria aberta em **Produtos**.
5. Clique em **Gerar relatório** e aguarde o modelo. Selecione a data no **Histórico de relatórios** para consultar uma análise anterior.

Use um único worker para que o bloqueio em memória da API impeça importações e gerações simultâneas. Esses POSTs ficam abertos até a conclusão da operação.

## Uso pela API

Com o servidor ativo, abra a [documentação interativa do FastAPI](http://127.0.0.1:8000/docs). Cada rota traz o schema da resposta e os erros possíveis; os modelos ficam em [src/schemas.py](src/schemas.py).

| Método e rota | Retorno |
| --- | --- |
| `GET /` | Painel web. |
| `GET /health` | JSON `{"status":"ok"}`. Verifica apenas se a API responde. |
| `GET /products` | Lista JSON dos produtos armazenados, ordenada por nota decrescente, quantidade de avaliações decrescente e ID crescente, com os produtos sem nota no fim. |
| `POST /products/import` | Sincroniza o catálogo e retorna o campo JSON `imported` com a quantidade de itens recebidos e processados. |
| `GET /insights/metrics` | JSON com totais, preço médio, métricas por categoria, ranking por nota e destaques. |
| `POST /insights` | Gera, salva e retorna um relatório em `text/markdown`. |
| `GET /insights` | Retorna o relatório mais recente em `text/markdown`. |
| `GET /insights/history` | Lista JSON com `id` e `created_at` de cada relatório, começando pelo mais recente. |
| `GET /insights/history/{report_id}` | Retorna o relatório do ID indicado em `text/markdown`. |
| `POST /pipeline/run` | Sincroniza o catálogo e gera um relatório em uma única chamada. Retorna o Markdown. |

### Exemplo de execução

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS -X POST http://127.0.0.1:8000/products/import
curl -fsS http://127.0.0.1:8000/insights/metrics
curl -fsS -X POST http://127.0.0.1:8000/insights
curl -fsS http://127.0.0.1:8000/insights/history
```

Os POSTs dispensam corpo na requisição. Para executar as duas etapas em uma chamada, use `curl -fsS -X POST http://127.0.0.1:8000/pipeline/run`. O pipeline grava os produtos antes da análise. Se a geração falhar, repita apenas `POST /insights` para reaproveitar o catálogo importado.

## Uso por scripts

É possível executar cada etapa diretamente, com o banco configurado e o ambiente virtual ativo.

```bash
python src/ingest.py
python src/transform.py
python src/analyze.py
```

| Script | Resultado |
| --- | --- |
| `src/ingest.py` | Salva a resposta bruta em `data/raw/products.json` e sincroniza a tabela `products`. |
| `src/transform.py` | Lê o catálogo do banco, grava `data/raw/summary.json` e imprime o resumo. |
| `src/analyze.py` | Recalcula e grava o resumo, chama o LLM, persiste o relatório na tabela `insight_reports` e imprime o Markdown. |

Execute `src/transform.py` separadamente para inspecionar as métricas sem chamar o LLM. Os arquivos em `data/raw/` são gerados durante a execução e ignorados pelo Git.

## Testes e qualidade de código

Os testes usam dados fixos e não acessam o banco, a Fake Store nem o LLM; as respostas dos provedores são simuladas. Os testes de rota usam o `TestClient` do FastAPI e cobrem as respostas de sucesso, os erros (404, 409, 422, 502 e 503) e o bloqueio de execuções simultâneas. O [ruff](https://docs.astral.sh/ruff/) verifica o estilo e a formatação, com a configuração em [pyproject.toml](pyproject.toml).

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -t .
ruff check .
ruff format --check .
```

Use `ruff check --fix .` e `ruff format .` para corrigir o que for automático. O [workflow de CI](.github/workflows/ci.yml) roda o lint, os testes em Python 3.11 e 3.12 e um teste do Docker Compose (sobe o banco e a API e consulta as rotas) a cada push na `main` e em cada pull request.

## Solução de problemas

| Sintoma | O que verificar |
| --- | --- |
| `/health` responde, mas o catálogo retorna HTTP 503 | Confira as credenciais, o host e a porta do PostgreSQL. Aplique `sql/schema.sql` no mesmo banco configurado no `.env`. |
| HTTP 409 ao gerar relatório | Sincronize o catálogo se ele estiver vazio. Se outra operação estiver em andamento, aguarde sua conclusão. |
| HTTP 502 ao sincronizar o catálogo | Verifique a conectividade com `API_URL` e se a fonte responde com uma lista JSON de produtos. |
| HTTP 502 ao gerar relatório com a API hospedada | Leia a mensagem: chave recusada (confira `LLM_API_KEY`), modelo não encontrado (confira `LLM_MODEL` e `LLM_API_URL`) ou limite de uso atingido (aguarde ou troque de plano). Uma mensagem de configuração indica que falta `LLM_API_KEY` ou `LLM_MODEL`, ou que `LLM_API_URL` não usa HTTPS. |
| HTTP 502 ao gerar relatório com o Ollama | Confirme que o Ollama está ativo no endereço de `OLLAMA_URL` (ou `OLLAMA_URL_DOCKER`, no Docker), confira `ollama list` e baixe o modelo configurado se necessário. Mensagens de tempo limite ou relatório vazio aparecem no painel. Se a mensagem disser que o relatório foi rejeitado, o modelo desrespeitou as métricas ou o prompt: tente novamente ou configure um modelo maior em `OLLAMA_MODEL`. |
| HTTP 404 ao consultar um relatório | Gere o primeiro relatório ou consulte `GET /insights/history` para obter um ID existente. |

## Estrutura do projeto

```text
.
├── .github/workflows/
│   └── ci.yml          # Lint e testes no GitHub Actions
├── .env.example        # Modelo de configuração
├── compose.yaml        # PostgreSQL, API e Ollama opcional
├── Dockerfile          # Imagem da API
├── pyproject.toml      # Metadados do projeto e configuração do ruff
├── requirements.txt    # Dependências Python
├── requirements-dev.txt  # Dependências de desenvolvimento
├── LICENSE             # Licença MIT
├── docs/
│   ├── adr/            # Registros de decisão de arquitetura
│   └── metricas.md     # Como cada métrica é calculada
├── specs/              # Especificação, plano e tarefas das funcionalidades
├── sql/
│   └── schema.sql      # Tabelas do catálogo e dos relatórios
├── src/
│   ├── api.py          # Rotas FastAPI e integração com o painel
│   ├── config.py       # Variáveis de ambiente e caminhos
│   ├── db.py           # Conexões PostgreSQL com psycopg2
│   ├── ingest.py       # Coleta HTTP e atualização do catálogo
│   ├── transform.py    # Agregações com Pandas
│   ├── analyze.py      # Montagem e validação dos relatórios
│   ├── llm.py          # Provedores de LLM: Ollama e API compatível com a da OpenAI
│   ├── schemas.py      # Modelos de resposta da API (Pydantic)
│   └── static/
│       ├── index.html
│       ├── dashboard.css
│       └── dashboard.js
└── tests/
    ├── test_analyze.py    # Achados, validação e montagem do relatório
    ├── test_api.py        # Rotas HTTP, erros e documentação OpenAPI
    ├── test_config.py     # Leitura das variáveis de ambiente do LLM
    ├── test_llm.py        # Provedores de LLM com respostas simuladas
    ├── test_ordering.py   # Ordenação dos produtos por avaliação
    └── test_transform.py  # Métricas e destaques com dados fixos
```

## Decisões de arquitetura

As principais decisões do projeto, com as alternativas descartadas e as consequências aceitas, estão registradas em [docs/adr](docs/adr/README.md). Entre elas, por que os números do relatório vêm do Pandas e o modelo só interpreta, por que o provedor de LLM é configurável, com o Ollama local como padrão, e por que a ingestão nunca remove produtos.

## Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).

## Autor

**Alexandre Pereira de Sousa** · [Portfólio](https://alexandre-sousa.vercel.app/) · [LinkedIn](https://www.linkedin.com/in/alexandre-psousa/) · [GitHub](https://github.com/aleesousa)
