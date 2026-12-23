# Guia de validação: Páginas por categoria, ordenação por avaliação e tema branco e dourado

## Pré-requisitos

- `.env` configurado com o banco ([README](../../README.md#configuração)) e o catálogo sincronizado: 20 produtos em 4 categorias.
- Ambiente virtual ativo.
- O Ollama **não** precisa estar ligado. Desligue-o para validar o FR-013.

## 1. Testes automatizados

```bash
python -m unittest discover -s tests -v
```

Resultado esperado: todos os testes passam, incluindo os de ordenação por avaliação, que cobrem nota decrescente, desempate por quantidade de avaliações e por ID, produtos sem nota no fim e lista vazia.

## 2. Contrato da API

```bash
python -m uvicorn src.api:app --host 127.0.0.1 --port 8000 --workers 1
curl -s http://127.0.0.1:8000/products | python -c "import json,sys; print([(p['id'], p['rating'], p['rating_count']) for p in json.load(sys.stdin)][:5])"
```

Resultado esperado: as notas aparecem em ordem decrescente, como em [contracts/products-api.md](contracts/products-api.md).

## 3. Páginas por categoria (História 1)

| Passo | Resultado esperado |
| --- | --- |
| Abrir `http://127.0.0.1:8000/#produtos` | O menu lateral mostra "Todas as categorias" e as 4 categorias em português. A página mostra 20 produtos. |
| Clicar em "Eletrônicos" no menu | O endereço muda para `#produtos/electronics`, o título passa a "Eletrônicos" e aparecem só os 6 produtos da categoria. A lista suspensa também mostra "Eletrônicos". |
| Escolher "Joias" na lista suspensa | O endereço, o título e o item ativo do menu mudam para Joias. |
| Recarregar a página (F5) | Joias continua aberta. |
| Usar o botão voltar | Eletrônicos volta a ser exibida. |
| Digitar "ssd" na busca dentro de Eletrônicos | Só os produtos de Eletrônicos com "ssd" no nome aparecem. |
| Abrir `#produtos/inexistente` | Abre "Todas as categorias", com o aviso de categoria não encontrada. |

## 4. Ordenação (História 2)

Em cada uma das 5 páginas (todas mais as 4 categorias), confira que a nota do primeiro cartão é a maior da página e que as notas não aumentam ao longo da grade (SC-002).

## 5. Tema (História 3)

| Verificação | Resultado esperado |
| --- | --- |
| Visão geral e produtos | Fundo e superfícies brancos ou claros. Item ativo, botões, ícones, barras e estrelas em dourado. Nenhum verde da paleta anterior (SC-005). |
| Contraste | Uma ferramenta de acessibilidade do navegador (por exemplo, o Lighthouse) não aponta falhas de contraste (SC-004). |
| Teclado | A tecla Tab mostra um contorno de foco dourado-escuro visível em links, botões e campos. |
| Tela estreita (≤ 600 px) | O menu e a lista de categorias continuam legíveis e utilizáveis. |

## 6. Conformidade

- O README descreve a navegação por categoria, a ordem de `GET /products` e o novo tema (FR-015).
- `git diff` não contém segredos.
