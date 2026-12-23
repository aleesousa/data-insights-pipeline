# 0001. Os números do relatório vêm do código, e o LLM só interpreta

- **Status**: Aceita
- **Data**: 2026-12-23

## Contexto

O relatório de insights era escrito inteiro pelo modelo a partir do resumo de métricas. Com o `qwen2.5:3b`, o texto saía em português e no formato pedido, mas errava os fatos. No relatório 2, por exemplo, o modelo:

- atribuiu a Eletrônicos o preço médio geral do catálogo, em vez do preço médio da categoria;
- disse que Joias era a categoria mais cara, quando a mais cara é Eletrônicos;
- criou uma seção de "Produtos Mais Vendidos", embora o catálogo não tenha dados de vendas e o prompt proibisse esse assunto;
- escreveu os preços em reais, quando os preços da Fake Store estão em dólares.

Três tentativas melhoraram o resultado sem resolvê-lo:

1. **Destaques calculados no Pandas** (`highlights`): comparações prontas, como a categoria mais cara e a mais barata. Os números errados sumiram, mas o modelo continuou trocando categorias nas frases.
2. **Validação antes de salvar**: rejeita valores ausentes das métricas e menções a vendas. Ela detecta números inventados, mas não rótulos trocados escritos com o número certo.
3. **Modelo maior** (`qwen3:8b`): passou em todas as validações, mas ainda errava fatos que nenhum controle detectava. Por exemplo, deu a Moda feminina a maior nota média (3,68), quando a maior é de Moda masculina (3,70), e disse que Eletrônicos era a única categoria acima do preço médio, quando Joias também está.

A constituição (princípio III) já exigia métricas determinísticas e um LLM restrito a interpretar o resumo. Na prática, um modelo que redige fatos a partir de números continua sendo uma fonte de fatos errados.

## Decisão

Mudar a divisão de trabalho entre o código e o modelo:

- **O código escreve os Principais Achados.** `build_findings` em [src/analyze.py](../../src/analyze.py) transforma as métricas em frases prontas, com todos os números, rankings e comparações: a ordem das categorias por preço e por nota, quantos produtos ficam acima da média e as notas dos produtos extremos.
- **O modelo só interpreta.** Ele recebe apenas os achados e devolve `resumo`, `alertas` e `recomendacoes` em JSON, com o esquema imposto pelo parâmetro `format` do Ollama. O código monta o Markdown final.
- **O texto do modelo é validado antes de ser salvo.** Um número só é aceito se aparecer igual nos achados (algarismos em nomes de produtos são ignorados), e menções a vendas, receita, faturamento ou demanda são rejeitadas.
- **Uma nova tentativa, depois erro.** Um texto rejeitado é gerado de novo uma vez. Se a segunda tentativa falhar, nada é salvo e a API responde HTTP 502 com os problemas encontrados.

## Alternativas consideradas

- **Só melhorar o prompt**: os destaques e as regras do prompt corrigiram os números, mas não as afirmações.
- **Usar um modelo ainda maior**: o `qwen3:8b` já errava fatos que passavam na validação. Um modelo maior reduziria a taxa de erro sem eliminá-la, e exigiria mais memória de GPU.
- **Validar as afirmações do texto livre**: checar frases como "a mais cara" contra as métricas foi testado como verificação extra, mas cobre só os padrões previstos. É frágil diante da variação natural do texto.
- **Gerar o relatório inteiro por template, sem LLM**: elimina o risco, mas perde o resumo, os alertas e as recomendações em linguagem natural, que são o motivo de usar um modelo.

## Consequências

- Todo número, ranking e comparação do relatório vem do Pandas e é coberto por testes automatizados sem o LLM.
- Lacunas nos achados viram erros do modelo. Quando faltava a nota do produto mais caro, o modelo escrevia "avaliação muito alta" para uma nota 2,20. Por isso, cada fato que o texto do modelo deve poder mencionar precisa estar nos achados.
- Ficou um limite conhecido: a validação não detecta interpretações erradas escritas sem números novos, como atribuir a uma categoria um fato que vale para o catálogo inteiro. Na rodada final, 8 de 8 textos do `qwen3:8b` passaram na validação, e a leitura deles encontrou 1 erro desse tipo e 2 imprecisões leves.
- Gerar um relatório pode falhar mesmo com o Ollama funcionando, quando o modelo é rejeitado duas vezes. O usuário vê o motivo e pode tentar de novo ou trocar de modelo.
- O modelo padrão passou a ser o `qwen3:8b`, escolhido por passar na validação com mais frequência (ver [0002](0002-llm-local-com-ollama.md)).

## Referências

- Issue #2, "Melhorar a precisão dos relatórios gerados pelo Ollama", e PR #3.
- Commits `5b1b6fb` (destaques), `336a18b` (validação) e `844cff2` (achados no código).
- Constituição, princípio III.
- [src/analyze.py](../../src/analyze.py): `build_findings`, `validate_insights` e `generate_valid_insights`.
