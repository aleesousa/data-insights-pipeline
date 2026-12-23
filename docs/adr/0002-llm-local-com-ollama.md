# 0002. LLM local com Ollama

- **Status**: Substituída por [0006](0006-provedor-de-llm-configuravel.md)
- **Data**: 2026-12-17

## Contexto

A etapa de análise precisa de um modelo de linguagem para redigir o resumo, os alertas e as recomendações do relatório. O projeto já trocou de provedor duas vezes:

1. **Gemini** (abril de 2026), a primeira versão.
2. **Groq** (maio de 2026), adotado porque o servidor do Gemini estava sobrecarregado.
3. **Ollama** (dezembro de 2026), junto com a integração ao Supabase.

Os provedores hospedados exigem chave de API e estão sujeitos a cotas, sobrecarga e mudanças de modelo fora do controle do projeto. O catálogo é pequeno (cerca de 20 produtos), então o pedido ao modelo é curto e cabe num modelo que roda numa GPU doméstica.

## Decisão

Gerar os relatórios com um modelo local servido pelo Ollama.

- A etapa de análise chama `http://127.0.0.1:11434/api/chat`, sem streaming, com `think: false` e um esquema JSON no parâmetro `format`.
- O modelo é configurável por `OLLAMA_MODEL`. O padrão é o `qwen3:8b`.
- Só a etapa de análise fala com o LLM. Produtos, métricas e relatórios já salvos continuam disponíveis com o Ollama desligado.

## Alternativas consideradas

- **Gemini**: foi o primeiro provedor e deixou de ser usado por instabilidade do serviço.
- **Groq**: substituiu o Gemini, mas mantém a dependência de chave, cota e disponibilidade de terceiros.
- **Outras APIs hospedadas**: modelos mais capazes, com custo por uso e envio dos dados para fora da máquina. A precisão maior não dispensaria a validação do [0001](0001-numeros-do-pandas-e-llm-so-interpreta.md).

## Consequências

- Não há chave de API, custo por uso nem cota, e os dados não saem da máquina.
- Quem quiser gerar relatórios precisa instalar o Ollama e baixar um modelo. O `qwen3:8b` levou cerca de 6 s por relatório numa RTX 3060 de 12 GB. Sem GPU, a geração fica bem mais lenta.
- Nem todo modelo serve. É preciso aceitar saída em JSON estruturado e respeitar `think: false`. O `qwen3:4b`, por exemplo, ignora `think: false` e escreve o raciocínio no conteúdo até esgotar o limite de tokens.
- A escolha do modelo tem efeito direto na taxa de rejeição: na comparação final, todos os textos do `qwen3:8b` passaram na validação, contra metade dos do `qwen2.5:3b`.
- O endereço do Ollama está fixo no código. Rodar o Ollama em outra máquina, ou implantar a API num servidor sem GPU, exige tornar essa URL configurável.
- Como o provedor fica isolado na etapa de análise, uma nova troca afeta só `generate_insights` em [src/analyze.py](../../src/analyze.py), como pede a constituição ("provedor intercambiável").

## Referências

- Commits `84d3468` (Gemini), `7e2f097` (troca por Groq) e `f743ffb` (Ollama e Supabase).
- Issue #2, comparação entre `qwen2.5:3b`, `qwen3:4b` e `qwen3:8b`.
- Constituição, princípio VI e restrições técnicas.
- README, seção "Prepare o Ollama".
