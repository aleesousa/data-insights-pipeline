# Modelo de dados: Páginas por categoria, ordenação por avaliação e tema branco e dourado

Esta funcionalidade não altera o esquema do banco (`sql/schema.sql`) nem a ingestão. As entidades abaixo descrevem como os dados existentes são usados na apresentação.

## Produto (existente, tabela `products`)

| Campo | Tipo | Observação |
| --- | --- | --- |
| `id` | inteiro | ID da fonte, único. Último critério de desempate. |
| `title` | texto | Usado na busca por nome. |
| `category` | texto | Nome original da fonte. Define a página de categoria. |
| `price` | decimal | Exibido em USD. |
| `image` | texto | Endereço da imagem. Só imagens `https:` são exibidas. |
| `rating` | decimal ou nulo | Nota média de 0 a 5. Nulo significa "Sem nota". |
| `rating_count` | inteiro, ≥ 0 | Quantidade de avaliações. Obrigatório no banco, com padrão 0 (`sql/schema.sql`). |

**Regra de ordenação (FR-007 e FR-008)**: a chave de ordenação é `(rating é nulo, -rating, -rating_count, id)`, em ordem crescente. Por ela:
1. Produtos com nota vêm antes dos produtos sem nota.
2. Entre produtos com nota, a nota maior vem primeiro.
3. Na mesma nota, vem primeiro quem tem mais avaliações.
4. Persistindo o empate, vem primeiro o menor `id`.
5. Produtos sem nota seguem a ordem crescente de `id`.

A ordem é total, porque `id` é único. A mesma entrada sempre produz a mesma saída.

## Categoria (derivada, sem tabela)

| Atributo | Origem | Observação |
| --- | --- | --- |
| `name` | valores distintos de `products.category` | Identificador usado no endereço, codificado. |
| `label` | tradução no painel | `electronics` → Eletrônicos, `jewelery` → Joias, `men's clothing` → Moda masculina e `women's clothing` → Moda feminina. Sem tradução, usa `name`. |
| `count` | produtos da categoria | Exibida no título da página. |

**Regras**:
- O conjunto de categorias é recalculado a cada carregamento ou sincronização do catálogo (FR-002).
- As categorias aparecem na navegação ordenadas por `label`, com a ordem alfabética do português.
- Uma categoria que não existe no catálogo carregado é inválida, e o painel volta para "Todas as categorias" (FR-009).

## Estado da página de produtos (no navegador)

| Estado | Origem | Valores |
| --- | --- | --- |
| Painel ativo | hash | `#insights` ou `#produtos...` |
| Categoria ativa | hash | `#produtos` = todas; `#produtos/<name codificado>` = uma categoria |
| Termo de busca | campo de busca | Texto livre, sem diferenciar maiúsculas, aplicado dentro da categoria ativa |

**Transições**:
- Escolher uma categoria no menu ou na lista suspensa altera o hash, que é o evento `hashchange`, e o painel exibe a categoria.
- Usar voltar e avançar dispara `hashchange` e restaura a categoria anterior.
- Hash com uma categoria inválida leva a `#produtos` por `replaceState`, com o aviso exibido.
- Uma sincronização recarrega o catálogo. Se a categoria ativa ainda existir, ela é mantida; se não, aplica-se a regra da categoria inválida.
