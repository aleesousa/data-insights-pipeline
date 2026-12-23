---

description: "Lista de tarefas: páginas por categoria, ordenação por avaliação e tema branco e dourado"
---

# Tarefas: Páginas por categoria, ordenação por avaliação e tema branco e dourado

**Entrada**: documentos de projeto em `specs/001-category-pages-gold-theme/`

**Pré-requisitos**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/) e [quickstart.md](./quickstart.md)

**Testes**: automatizados para a ordenação (História 2), que é a regra de negócio e fica no Python, como exige o princípio VII. O comportamento do painel estático (Histórias 1 e 3) é validado pelo roteiro manual do [quickstart.md](./quickstart.md), conforme a exceção do princípio VII (constituição v1.1.0).

**Organização**: as tarefas estão agrupadas por história de usuário, para que cada uma possa ser implementada e validada de forma independente.

## Formato: `[ID] [P?] [História] Descrição`

- **[P]**: pode ser feita em paralelo (arquivos diferentes, sem dependências pendentes).
- **[História]**: história de usuário à qual a tarefa pertence (US1, US2, US3).

---

## Fase 1: Preparação

**Objetivo**: deixar a branch pronta para esta funcionalidade.

- [X] T001 Atualizar a `main` local e criar a branch `001-category-pages-gold-theme` a partir dela. As mudanças da `feat/destaques-metricas` já estão mescladas.
- [X] T002 Confirmar que a suíte atual passa antes de qualquer mudança, com `python -m unittest discover -s tests -v`

---

## Fase 2: Base (pré-requisitos bloqueantes)

**Objetivo**: estrutura compartilhada pelas Histórias 1 e 2 no painel.

**⚠️ Crítico**: as tarefas das Histórias 1 e 2 em `src/static/dashboard.js` dependem desta fase.

- [X] T003 Extrair em src/static/dashboard.js a leitura do hash para uma função `parseRoute()`, que devolve `{ panel: "insights" | "products", category: string | null }`. `#produtos/<x>` decodifica `<x>` com `decodeURIComponent` (Categoria.name em data-model.md). Um hash fora do padrão continua abrindo produtos, como define a seção Compatibilidade de contracts/dashboard-routes.md. Reescrever `showPanel()` para usar essa função, sem mudar o comportamento atual.

**Checkpoint**: o painel funciona como antes, com `#insights` e `#produtos`.

---

## Fase 3: História 1 - Navegar pelo catálogo em páginas por categoria (Prioridade: P1) 🎯 MVP

**Objetivo**: cada categoria tem uma página própria, com endereço `#produtos/<categoria>`, acessível pelo menu lateral e pela lista suspensa, que ficam sempre sincronizados.

**Teste independente**: seção 3 do [quickstart.md](./quickstart.md). Escolher cada categoria no menu e conferir o título, a contagem, os produtos, o endereço, o recarregamento, voltar e avançar e a categoria inexistente.

### Implementação da História 1

- [X] T004 [P] [US1] Em src/static/index.html, adicionar sob o link "Produtos" do menu lateral uma lista vazia `<ul id="category-nav">`, com `aria-label="Categorias"`, que o JavaScript vai preencher. A sublista fica sempre visível no menu, inclusive na Visão geral, para que qualquer categoria esteja a 1 clique de qualquer tela (SC-001). Trocar o título fixo "Catálogo de produtos" (`#products-title`) e a descrição da página de produtos por elementos que recebem o nome da categoria ativa e a contagem.
- [X] T005 [US1] Em src/static/dashboard.js, criar `buildCategories(catalog)`, que devolve as categorias distintas com `name`, `label` e `count`, ordenadas por `label` com `localeCompare(..., "pt-BR")` (Categoria.name, Categoria.label e Categoria.count em data-model.md). Reaproveitar `categoryLabel()`.
- [X] T006 [US1] Em src/static/dashboard.js, criar `renderCategoryNav(categories, active)`, que preenche `#category-nav` com "Todas as categorias" (`#produtos`) e um link por categoria (`#produtos/` mais `encodeURIComponent(name)`) e marca o item ativo com `aria-current="page"`. Em `loadProducts()`, preencher também a lista suspensa `#category` com as mesmas categorias (depende de T004 e T005).
- [X] T007 [US1] Em src/static/dashboard.js, fazer do hash a única fonte da categoria ativa (FR-006):
  - O evento `change` de `#category` passa a atribuir `location.hash`, sem chamar `renderProducts` diretamente.
  - `showPanel()` lê a categoria por `parseRoute()`, ajusta `#category.value`, o menu, o título com `label` e a contagem, e chama `renderProducts(category)`.
  - `renderProducts` filtra pela categoria recebida e pela busca, sem ler a lista suspensa.
  - O catálogo é buscado uma única vez: na troca de categoria, só recarrega se ainda não houver catálogo carregado.
- [X] T008 [US1] Em src/static/dashboard.js, tratar a categoria inexistente (FR-009 e research.md §5). Depois que o catálogo carrega, se a categoria do hash não estiver em `buildCategories`, chamar `history.replaceState(null, "", "#produtos")`, exibir todas as categorias e mostrar em `#products-status` "Categoria não encontrada. Exibindo todas as categorias.". Com o catálogo vazio, o menu mostra só "Todas as categorias".
- [X] T009 [US1] Em src/static/dashboard.js, depois de clicar em "Sincronizar catálogo", recarregar o catálogo e reconstruir o menu e a lista suspensa, mantendo a categoria ativa se ela ainda existir. Se não existir, aplicar T008. Ajustar a mensagem de busca sem resultados para "Nenhum produto desta categoria corresponde à busca." quando houver uma categoria ativa.
- [X] T010 [P] [US1] Em src/static/dashboard.css, estilizar `#category-nav` como sublista recuada sob "Produtos", com alvos de toque de pelo menos 44 px e estado `[aria-current]`, usando os tokens atuais. Ajustar as media queries de `max-width: 790px` e `600px` para que a sublista continue utilizável em telas estreitas.

**Checkpoint**: a História 1 funciona sozinha. Os produtos ainda aparecem na ordem atual, por ID.

---

## Fase 4: História 2 - Ver primeiro os produtos mais bem avaliados (Prioridade: P1)

**Objetivo**: `GET /products` entrega os produtos por avaliação, e todas as páginas preservam essa ordem.

**Teste independente**: testes automatizados e seções 2 e 4 do [quickstart.md](./quickstart.md).

### Testes da História 2 ⚠️

> Escrever os testes antes da implementação e confirmar que falham.

- [X] T011 [P] [US2] Criar tests/test_ordering.py com `unittest` e dados fixos, sem banco, cobrindo `order_by_rating`:
  - nota decrescente (Produto.rating em data-model.md);
  - desempate por quantidade de avaliações decrescente (Produto.rating_count);
  - desempate final por ID crescente (Produto.id);
  - produtos com `rating` nulo por último, por ID crescente;
  - todos sem nota, ordenados por ID;
  - lista vazia;
  - a mesma entrada embaralhada produz a mesma saída (FR-008);
  - a lista de entrada não é alterada.

### Implementação da História 2

- [X] T012 [US2] Implementar em src/transform.py a função pura `order_by_rating(products: list[dict]) -> list[dict]`, com a chave de ordenação de data-model.md (Produto.rating, Produto.rating_count e Produto.id), usando `sorted` e sem alterar a lista recebida. Valores `Decimal` vindos do banco devem ser comparados corretamente. Não mudar `transform()` nem `db.list_products()` (depende de T011).
- [X] T013 [US2] Em src/api.py, fazer `GET /products` retornar `transform.order_by_rating(db.list_products())`, conforme contracts/products-api.md. `GET /insights/metrics` continua usando `db.list_products()` sem alteração. Em tests/test_ordering.py, acrescentar um teste que chama `api.products()` com `db.list_products` substituído por `unittest.mock.patch` (dados fixos e fora de ordem) e confere que o resultado sai na ordem por avaliação, sem banco e sem dependência nova (depende de T012).
- [X] T014 [US2] Em src/static/dashboard.js, garantir que `renderProducts` mantenha a ordem recebida da API ao filtrar por categoria e busca, sem reordenar no cliente, e que os cartões sem nota continuem exibindo "Sem nota".

**Checkpoint**: as Histórias 1 e 2 funcionam juntas, e cada uma também funciona sozinha.

---

## Fase 5: História 3 - Usar o painel com um visual branco e dourado (Prioridade: P2)

**Objetivo**: substituir a paleta verde por base branca com destaques dourados, com contraste AA.

**Teste independente**: seção 5 do [quickstart.md](./quickstart.md).

### Implementação da História 3

- [X] T015 [US3] Em src/static/dashboard.css, substituir os tokens de `:root` pelos de research.md §6 (`--background`, `--surface`, `--ink`, `--muted`, `--gold-text`, `--gold-icon`, `--gold`, `--gold-hover`, `--tint`, `--line`, `--error`, `--disabled-ink` e `--disabled-bg`). Remover `--accent`, `--accent-hover`, `--sidebar` e `--focus`, ou redefini-los a partir dos novos tokens, e atualizar todas as referências. O foco (`:focus-visible`) passa a usar `--gold-text`.
- [X] T016 [US3] Em src/static/dashboard.css, trocar o menu lateral escuro por um branco:
  - `.sidebar` com fundo `--surface`, texto `--ink` e borda direita `--line`;
  - `.brand-mark` com fundo `--gold` e ícone `--ink`;
  - `nav a:hover` com fundo `--tint`;
  - `nav a[aria-current]` com fundo `--tint`, texto `--gold-text` e ícone `--gold-icon`;
  - `.source` com borda `--line` e textos `--muted` e `--ink`;
  - contorno de foco do menu em `--gold-text`.
  
  O mesmo vale para a sublista `#category-nav` (depende de T015).
- [X] T017 [US3] Em src/static/dashboard.css, aplicar o dourado ao restante do painel (depende de T015):
  - botões com fundo `--gold`, texto `--ink` e hover `--gold-hover`, e estado desabilitado com texto `--disabled-ink` sobre `--disabled-bg` (research.md §6);
  - `.metric-icon` e as variantes `.violet` e `.amber` unificadas em fundo `--tint` e ícone `--gold-icon`;
  - barras de `.chart meter` com valor `--gold` e trilha `--line`, nas regras `-webkit-` e `-moz-`;
  - bordas de campos em `--line`, com foco dourado;
  - `.status.error` em `--error`;
  - avisos (`.notice`) e cartões nos tons do tema.
- [X] T018 [US3] Em src/static/dashboard.js, ajustar `productCard` para exibir, antes da nota, o ícone de estrela que já existe em src/static/index.html (`#icon-star`), com `aria-hidden="true"`, e em src/static/dashboard.css colori-lo com `--gold-icon`. Produtos sem nota não exibem a estrela.
- [X] T019 [US3] Buscar em src/static/dashboard.css cores fixas restantes da paleta verde (por exemplo `#146253`, `#3c967e`, `#8fddc2`, `#112c2d`, `#e7f4ee`, `#b5c7c2`, `#536f68` e `#9ce0ce`) e substituí-las pelos tokens, para que nenhuma cor verde permaneça (SC-005).

**Checkpoint**: as três histórias funcionam e o painel está no novo tema.

---

## Fase 6: Acabamento e conformidade

**Objetivo**: documentação e verificação final, segundo o fluxo de desenvolvimento da constituição.

- [X] T020 [P] Atualizar README.md (FR-015):
  - na seção "Uso pelo painel", descrever a navegação por categoria (menu lateral, lista suspensa e links `#produtos/<categoria>`) e a ordem dos produtos por avaliação;
  - na tabela "Uso pela API", mudar `GET /products` de "ordenada por ID" para a nova ordem;
  - mencionar o tema branco e dourado onde o painel é apresentado.
- [X] T021 Rodar `python -m unittest discover -s tests -v` e confirmar que todos os testes passam, os novos e os existentes.
- [ ] T022 Executar o roteiro completo de specs/001-category-pages-gold-theme/quickstart.md com o Ollama desligado (FR-013), incluindo a verificação de contraste com o Lighthouse e a tela estreita.
- [ ] T023 Revisar o `git diff`: nenhum segredo, nenhum arquivo de `data/raw/` e textos novos em pt-BR. Fazer commits no padrão Conventional Commits, por exemplo `feat(api): ordena produtos por avaliação`, `feat(painel): adiciona páginas por categoria`, `feat(painel): aplica tema branco e dourado` e `docs: descreve navegação por categoria`.

---

## Dependências e ordem de execução

### Dependências entre fases

- **Preparação (Fase 1)**: sem dependências.
- **Base (Fase 2)**: depende da Fase 1 e bloqueia as tarefas da História 1 em `dashboard.js`.
- **História 1 (Fase 3)**: depende da Fase 2.
- **História 2 (Fase 4)**: T011 a T013 (backend) dependem só da Fase 1. T014 depende de T007, porque mexe no `renderProducts` reescrito.
- **História 3 (Fase 5)**: depende só da Fase 1. Para estilizar a sublista em T016, convém concluir antes T004 e T010.
- **Acabamento (Fase 6)**: depende das histórias desejadas.

### Dentro de cada história

- História 1: T004 e T005 → T006 → T007 → T008 → T009. T010 pode ser feita em paralelo.
- História 2: T011 (deve falhar) → T012 → T013 → T014.
- História 3: T015 → T016 → T017 → T018 → T019 (todas no mesmo CSS, em sequência).

### Oportunidades de paralelismo

- T004 (HTML), T010 (CSS) e T011 (teste) tocam arquivos diferentes e podem começar juntas.
- O backend da História 2 (T011 a T013) pode ser feito em paralelo com toda a História 1.
- A História 3 (CSS) pode ser feita em paralelo com o backend da História 2.
- Tarefas no mesmo arquivo (`dashboard.js` ou `dashboard.css`) devem ser feitas em sequência.

---

## Exemplo de paralelismo

```text
# Em paralelo, logo após a Fase 2:
Tarefa: "T004 [US1] Sublista de categorias e título dinâmico em src/static/index.html"
Tarefa: "T011 [US2] Testes de order_by_rating em tests/test_ordering.py"
Tarefa: "T010 [US1] Estilo da sublista em src/static/dashboard.css"

# Depois:
Tarefa: "T012 [US2] order_by_rating em src/transform.py"   (backend)
Tarefa: "T005-T009 [US1] Roteamento por categoria em src/static/dashboard.js"   (frontend)
```

---

## Estratégia de implementação

### MVP primeiro (só a História 1)

1. Fases 1 e 2.
2. Fase 3 (História 1).
3. **Parar e validar** pela seção 3 do quickstart.

### Entrega incremental

1. Preparação e base: o painel continua igual.
2. História 1: páginas por categoria (MVP).
3. História 2: os mais bem avaliados primeiro (API e testes).
4. História 3: tema branco e dourado.
5. Acabamento: README, testes e roteiro completo.

---

## Notas

- O banco (`sql/schema.sql`) e a ingestão não mudam nesta funcionalidade.
- Os testes não podem depender do banco nem do Ollama.
- Faça um commit por grupo lógico de tarefas, no padrão Conventional Commits.
