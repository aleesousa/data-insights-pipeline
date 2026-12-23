# Contrato: endereços do painel

O painel continua sendo servido em `GET /`. A tela exibida é escolhida pelo hash do endereço.

| Hash | Tela |
| --- | --- |
| `#insights` | Visão geral: métricas, gráfico, ranking e relatórios. |
| `#produtos` (ou hash vazio, como já acontece hoje) | Produtos de todas as categorias. |
| `#produtos/<categoria>` | Produtos de uma categoria. `<categoria>` é o nome original da fonte, codificado com `encodeURIComponent`. |

## Exemplos

| Endereço | Título da página |
| --- | --- |
| `http://127.0.0.1:8000/#produtos` | Todas as categorias |
| `http://127.0.0.1:8000/#produtos/electronics` | Eletrônicos |
| `http://127.0.0.1:8000/#produtos/men's%20clothing` | Moda masculina |
| `http://127.0.0.1:8000/#produtos/inexistente` | Todas as categorias, com o aviso "Categoria não encontrada. Exibindo todas as categorias." |

## Garantias

- Os links continuam válidos ao recarregar ou compartilhar a página, enquanto a categoria existir no catálogo (SC-003).
- Voltar e avançar no navegador percorrem as categorias visitadas.
- O item do menu e a opção da lista suspensa correspondentes ao hash ficam marcados como ativos. No menu, a marcação usa `aria-current="page"`.
- A busca por nome não altera o hash e se aplica à categoria ativa.

## Compatibilidade

- O endereço `#produtos`, usado hoje, continua abrindo todas as categorias.
- Hoje, qualquer hash diferente de `#insights` abre a tela de produtos. Isso se mantém para hashes desconhecidos fora do padrão `#produtos/...`.
