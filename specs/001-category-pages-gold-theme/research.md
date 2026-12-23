# Pesquisa: Páginas por categoria, ordenação por avaliação e tema branco e dourado

Não havia itens marcados como NEEDS CLARIFICATION no contexto técnico. Esta pesquisa registra as decisões de projeto e as alternativas avaliadas.

## 1. Onde ordenar os produtos

- **Decisão**: o backend entrega `GET /products` já ordenado por avaliação. A ordem é calculada por uma função pura em `src/transform.py` (`order_by_rating`), que recebe a lista vinda de `db.list_products()`. O painel preserva essa ordem ao filtrar.
- **Justificativa**: a ordenação fica determinística e coberta por teste automatizado com `unittest` e dados fixos, sem banco, como pedem os princípios III e VII. O projeto não tem ferramenta de teste para JavaScript, e adicionar uma (Node, Jest ou Vitest) seria uma dependência nova sem necessidade concreta (princípio I). `db.list_products()` continua ordenando por ID, então as métricas não mudam.
- **Alternativas consideradas**:
  - `ORDER BY rating DESC NULLS LAST, rating_count DESC, id` no SQL: simples, mas só seria testável com um PostgreSQL real, o que viola o princípio VII.
  - Ordenar só no JavaScript: sem cobertura automatizada.
  - Parâmetro `?order=rating`: flexibilidade que nenhum cliente usa hoje. Fica para quando houver um segundo critério.

## 2. Regra de ordenação

- **Decisão**: chave `(sem_nota, -rating, -rating_count, id)`. Produtos com nota vêm primeiro, por nota decrescente, depois por quantidade de avaliações decrescente e, por fim, por ID crescente. Produtos sem nota ficam por último, por ID crescente.
- **Justificativa**: atende aos FR-007 e FR-008. O ID é único, então a ordem é total e estável.
- **Alternativas consideradas**: nota ponderada pela quantidade de avaliações (média bayesiana). Foi descartada porque a spec define "melhores avaliações" como a nota.

## 3. Como representar a página de cada categoria

- **Decisão**: roteamento pelo hash do endereço, que o painel já usa (`#insights` e `#produtos`). Os formatos são `#produtos` para todas as categorias e `#produtos/<categoria>` para uma categoria, com o nome da fonte codificado por `encodeURIComponent`, por exemplo `#produtos/men's%20clothing`. A filtragem acontece no navegador, sobre o catálogo carregado uma única vez.
- **Justificativa**: recarregar, compartilhar o link e usar voltar e avançar passam a funcionar sem mudar o servidor (FR-004). Com 20 produtos, filtrar no cliente é instantâneo (SC-006) e evita uma chamada por categoria.
- **Alternativas consideradas**:
  - Rotas no servidor (`/categorias/{nome}`): exigiriam servir o HTML em várias rotas, sem ganho.
  - `GET /products?category=`: uma chamada ao servidor a cada troca, desnecessária com este volume.
  - History API (`pushState`): endereços mais limpos, mas exigiria uma rota de fallback no servidor.

## 4. Navegação por categoria e sincronia com o filtro

- **Decisão**: o menu lateral ganha uma sublista sob "Produtos", gerada a partir das categorias do catálogo: "Todas as categorias" e uma entrada por categoria, ordenadas pelo nome em português. A lista suspensa de categoria continua na barra de ferramentas. Escolher uma opção nela altera o hash, e o hash é a única fonte do estado. Menu e lista suspensa são atualizados a partir dele, com `aria-current="page"` na entrada ativa.
- **Justificativa**: um único estado, o hash, garante que os dois controles mostrem sempre a mesma categoria (FR-006). A partir de qualquer tela, a categoria fica a um clique (SC-001).
- **Alternativas consideradas**: abas acima da grade. Duplicariam a navegação e ocupariam espaço em telas estreitas.

## 5. Categoria inválida e catálogo vazio

- **Decisão**: se o hash aponta para uma categoria que não existe no catálogo carregado, o painel troca o hash para `#produtos` com `history.replaceState`, sem criar uma entrada no histórico, e mostra o aviso "Categoria não encontrada. Exibindo todas as categorias." no status da página. Com o catálogo vazio, a sublista mostra só "Todas as categorias".
- **Justificativa**: atende ao FR-009 e aos casos de borda, e o botão voltar não leva de novo ao link inválido.

## 6. Paleta branca e dourada com contraste AA

- **Decisão**: tokens CSS em `:root`, substituindo os verdes. As razões de contraste foram calculadas pela fórmula do WCAG 2.x.

  | Token | Cor | Uso | Contraste |
  | --- | --- | --- | --- |
  | `--background` | `#faf8f3` | Fundo da página | — |
  | `--surface` | `#ffffff` | Cartões, painéis, menu lateral | — |
  | `--ink` | `#1f1b14` | Texto principal | 17,1:1 sobre branco |
  | `--muted` | `#6b604c` | Texto secundário | 6,2:1 sobre branco e 5,8:1 sobre o fundo |
  | `--gold-text` | `#7a5c14` | Texto dourado, item ativo, links, foco | 6,2:1 sobre branco e 5,5:1 sobre `--tint` |
  | `--gold-icon` | `#a8832f` | Ícones, estrelas e bordas de destaque | 3,5:1 sobre branco e 3,1:1 sobre `--tint` (mínimo de 3:1) |
  | `--gold` | `#c9a44c` | Fundo de botões e barras do gráfico | Texto `--ink` sobre ele: 7,3:1 |
  | `--gold-hover` | `#b48f36` | Botão em hover | Texto `--ink`: 5,7:1 |
  | `--tint` | `#f7f0dd` | Fundo do item ativo e dos ícones de indicador | Texto `--ink`: 15,1:1 |
  | `--line` | `#e9e2d2` | Divisórias (decorativas) | — |
  | `--error` | `#9a3324` | Mensagens de erro | 7,3:1 |
  | `--disabled-bg` | `#e6dcc4` | Fundo de botão desabilitado | — |
  | `--disabled-ink` | `#5c5240` | Texto de botão desabilitado | 5,6:1 sobre `--disabled-bg` |

- **Justificativa**: o dourado claro sobre branco (`#c9a44c`, 2,4:1) não serve para texto nem ícones. Ele fica restrito a fundos com texto escuro e a elementos decorativos com valor também escrito em texto, como as barras do gráfico. O menu lateral passa a ser branco com uma borda dourada sutil, o que deixa o visual mais atual e claro.
- **Alternativas consideradas**:
  - Menu lateral escuro (preto) com dourado: elegante, mas foge do pedido de base branca.
  - Gradientes dourados: prejudicam a legibilidade e o contraste.
  - Cores fixas espalhadas pelo CSS: dificultam manter o tema. Todas as cores passam a usar os tokens.
