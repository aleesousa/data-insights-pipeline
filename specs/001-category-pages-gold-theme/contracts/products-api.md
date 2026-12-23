# Contrato: GET /products

Muda apenas a **ordem** dos itens. O formato da resposta continua o mesmo.

## Requisição

`GET /products`, sem parâmetros.

## Resposta 200

`application/json`: lista de produtos.

```json
[
  {
    "id": 1,
    "title": "Exemplo",
    "category": "electronics",
    "price": 109.95,
    "description": "...",
    "image": "https://...",
    "rating": 3.9,
    "rating_count": 120
  }
]
```

Os campos são os mesmos de hoje. O exemplo é ilustrativo, e as colunas retornadas continuam sendo as da tabela `products`.

## Ordem (mudança)

| Antes | Depois |
| --- | --- |
| `id` crescente | Nota decrescente, depois `rating_count` decrescente, depois `id` crescente. Produtos sem nota ficam por último, por `id` crescente. |

Veja a regra completa em [data-model.md](../data-model.md#produto-existente-tabela-products).

## Erros (sem mudança)

| Status | Quando | Corpo |
| --- | --- | --- |
| 503 | Banco indisponível ou esquema ausente | `{"detail": "<mensagem em português>"}` |

## Fora do contrato

- `GET /insights/metrics` não muda. As métricas continuam abrangendo todo o catálogo (FR-014).
- Não há filtro por categoria no servidor. A filtragem acontece no painel.
