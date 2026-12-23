# Plano de implementação: Páginas por categoria, ordenação por avaliação e tema branco e dourado

**Branch**: `001-category-pages-gold-theme`, a ser criada a partir da `main` | **Data**: 2026-12-23 | **Spec**: [spec.md](./spec.md)

## Resumo

O painel passa a ter uma página por categoria, acessível por uma sublista no menu lateral e pela lista suspensa de categoria. As duas estão sincronizadas pelo hash do endereço (`#produtos/<categoria>`). Em toda página, os produtos aparecem do mais bem avaliado para o menos avaliado. A ordem vem pronta do backend em `GET /products` e é calculada por uma função pura e testada em `src/transform.py`. O visual troca a paleta verde por uma base branca com destaques dourados, definidos em tokens CSS com contraste AA medido. Não há mudança no banco nem na ingestão.

## Contexto técnico

**Linguagem/versão**: Python 3.11+ (ambiente atual em 3.12) e JavaScript puro no navegador, sem build.

**Dependências principais**: FastAPI, Uvicorn, Pandas e psycopg2. Nenhuma dependência nova.

**Armazenamento**: PostgreSQL (Supabase ou local). Esquema inalterado.

**Testes**: `unittest` da biblioteca padrão (`python -m unittest discover -s tests`), com dados fixos e sem banco nem LLM.

**Plataforma**: servidor local com Uvicorn e navegadores modernos (desktop e celular).

**Tipo de projeto**: serviço web com painel estático servido pelo próprio FastAPI.

**Metas de desempenho**: troca de categoria em menos de 1 s (SC-006). Com 20 produtos filtrados no cliente, a troca é praticamente instantânea.

**Restrições**: contraste AA (4,5:1 para texto e 3:1 para ícones e texto grande). Textos em pt-BR. Funcionamento com o Ollama desligado.

**Escala/escopo**: 20 produtos, 4 categorias e 2 telas (visão geral e produtos), sem paginação.

## Verificação de conformidade com a constituição

*Portão: deve passar antes da Fase 0 e ser reavaliada após a Fase 1.*

| Princípio | Avaliação | Situação |
| --- | --- | --- |
| I. Simplicidade e modularidade | Ordenação em uma função pura em `transform`, roteamento pelo hash que já existe e nenhuma dependência ou camada nova. | ✅ |
| II. PostgreSQL como fonte da verdade | Sem mudança de esquema nem de ingestão. Os produtos continuam vindo do banco. | ✅ |
| III. Métricas determinísticas e LLM restrito | A ordenação tem desempate total por `id`. As métricas e o prompt não mudam. | ✅ |
| IV. Português do Brasil | Títulos de categoria, avisos e rótulos novos em pt-BR. README atualizado em pt-BR. | ✅ |
| V. Segredos e conexão segura | Nenhum segredo envolvido. A conexão continua a mesma. | ✅ |
| VI. Funcionamento sem LLM | Categorias, ordenação e tema não dependem do Ollama. Validado no quickstart com o Ollama desligado. | ✅ |
| VII. Testes e documentação (v1.1.0) | A regra de negócio (ordenação) fica no Python e é coberta por `unittest`, incluindo a ligação em `GET /products`. O roteamento e o tema, no painel estático, são validados pelo roteiro manual do [quickstart.md](./quickstart.md), como permite a exceção do princípio VII. README atualizado. | ✅ |
| VIII. Conventional Commits | Commits previstos: `feat(painel): ...`, `feat(api): ...`, `test: ...` e `docs: ...`. | ✅ |

**Reavaliação após a Fase 1**: o desenho final (contratos e modelo de dados) mantém todos os itens acima, sem desvios, segundo a constituição v1.1.0.

## Estrutura do projeto

### Documentação (desta funcionalidade)

```text
specs/001-category-pages-gold-theme/
├── plan.md              # Este arquivo
├── research.md          # Fase 0: decisões e paleta com contraste medido
├── data-model.md        # Fase 1: produto, categoria e estado da página
├── quickstart.md        # Fase 1: roteiro de validação
├── contracts/
│   ├── products-api.md      # Nova ordem de GET /products
│   └── dashboard-routes.md  # Endereços #produtos e #produtos/<categoria>
├── checklists/
│   └── requirements.md
└── tasks.md             # Fase 2 (/speckit-tasks)
```

### Código-fonte (raiz do repositório)

```text
src/
├── transform.py        # + order_by_rating(products): ordenação determinística
├── api.py              # GET /products passa a usar transform.order_by_rating
└── static/
    ├── index.html      # Sublista de categorias no menu e título dinâmico da página
    ├── dashboard.js    # Roteamento por hash, sincronia entre menu e lista suspensa, aviso de categoria inválida
    └── dashboard.css   # Novos tokens branco e dourado e remoção das cores verdes fixas

tests/
└── test_ordering.py    # Testes de order_by_rating

README.md               # Navegação por categoria, ordem de GET /products e tema
```

**Decisão de estrutura**: mantém-se a estrutura atual de projeto único (`src/` por etapa e `src/static/` para o painel), sem novos módulos.

## Observações de integração

- `db.list_products()` continua ordenando por `id`. Assim, `GET /insights/metrics` não é afetado, e a nova ordem vale só para `GET /products`.

## Rastreamento de complexidade

Nenhum desvio da constituição v1.1.0. A validação manual do painel deixou de ser um desvio após a emenda do princípio VII.
