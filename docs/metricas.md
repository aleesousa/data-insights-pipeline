# Métricas do catálogo

As métricas são calculadas pelo Pandas em [src/transform.py](../src/transform.py), com base nos produtos armazenados no PostgreSQL.

| Métrica | Como é calculada |
| --- | --- |
| Total de produtos e categorias | Contagem de itens persistidos e de categorias distintas. |
| Preço médio | Média dos preços dos produtos, arredondada a duas casas decimais e exibida em USD no painel. |
| Métricas por categoria | Quantidade de produtos, preço médio e nota média. O gráfico do painel exibe a quantidade por categoria. |
| Produtos mais bem avaliados | Até cinco produtos com nota, ordenados por nota decrescente e por ID crescente em caso de empate. |
| Destaques (`highlights`) | Comparações prontas para o relatório: categoria mais cara e mais barata, razão entre os dois preços médios, quantidade de produtos e lista de categorias acima do preço médio geral, categoria mais bem avaliada e pior avaliada (sem considerar categorias sem nota), e produtos mais caro e mais barato, com as notas. Usam as médias arredondadas da tabela por categoria, e os empates são resolvidos pelo nome da categoria ou pelo menor ID. O modelo recebe esses destaques para não precisar comparar números sozinho. |

As médias de notas consideram os produtos com nota disponível e atribuem o mesmo peso a cada um. O catálogo fornece preços e avaliações. O prompt orienta o modelo a se limitar a esses dados ao escrever o resumo executivo, os principais achados, os alertas e as recomendações.
