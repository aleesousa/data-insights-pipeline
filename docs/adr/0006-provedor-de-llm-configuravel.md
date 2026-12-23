# 0006. Provedor de LLM configurável, com o Ollama como padrão

- **Status**: Aceita
- **Data**: 2026-12-23

## Contexto

O [0002](0002-llm-local-com-ollama.md) adotou o Ollama local para gerar os relatórios. A decisão eliminou chave de API, cota e custo por uso, mas prendeu a geração a uma máquina com o Ollama instalado e, na prática, com GPU.

Isso impede dois usos do projeto:

- rodar o pipeline completo num computador sem GPU ou sem o Ollama;
- publicar uma demonstração num servidor, onde não há GPU e o Ollama ficaria lento demais.

A constituição já pedia um "provedor intercambiável, configurado via variáveis de ambiente", e o 0002 previa que uma troca afetaria só a etapa de análise.

## Decisão

O provedor do LLM é escolhido por `LLM_PROVIDER`:

- **`ollama`** (padrão): o comportamento do 0002, com a API nativa `/api/chat`, `think: false` e o esquema JSON no parâmetro `format`.
- **`openai`**: qualquer API compatível com o `/chat/completions` da OpenAI, configurada por `LLM_API_URL`, `LLM_API_KEY` e `LLM_MODEL`. O endereço padrão é o do Groq.

A comunicação com os provedores fica em [src/llm.py](../../src/llm.py). O [src/analyze.py](../../src/analyze.py) monta o prompt, interpreta o JSON e aplica a validação do [0001](0001-numeros-do-pandas-e-llm-so-interpreta.md), igual para os dois provedores. O provedor só é montado ao gerar um relatório, então uma configuração inválida resulta em HTTP 502 nessa rota, sem afetar o restante da aplicação (constituição, princípio VI).

## Alternativas consideradas

- **Manter só o Ollama**: impede a demonstração online e exige GPU de quem quiser testar o projeto.
- **SDKs oficiais de cada provedor**: exigiriam uma dependência e um adaptador por provedor. O formato da OpenAI já é aceito por Groq, OpenAI, OpenRouter, LM Studio e outros, e o `requests` já está no projeto.
- **Uma biblioteca de abstração de LLMs**: resolveria a troca de provedor, mas acrescenta uma dependência grande para duas chamadas HTTP simples.
- **Usar o endpoint compatível com a OpenAI que o próprio Ollama oferece**: unificaria o código, mas perderia o `think: false` e o esquema JSON no `format`, que o 0002 mostrou serem necessários para os modelos locais.

## Consequências

- O projeto roda sem GPU e pode ser publicado com uma API hospedada. O Ollama continua sendo o padrão, então nada muda para quem já usa.
- Com a API hospedada, voltam a chave, a cota e a dependência de terceiros que o 0002 tinha eliminado, e os achados do catálogo saem da máquina. Para um catálogo público como o da Fake Store, isso foi aceito.
- O provedor hospedado recebe `response_format: {"type": "json_object"}` em vez do esquema completo, porque nem todo provedor aceita `json_schema`. O formato é conferido pelo código, e um JSON fora do esperado gera uma nova tentativa, como já acontecia.
- A chave segue o princípio V da constituição: ela vem do `.env`, vai só no cabeçalho `Authorization` e nunca aparece em logs nem em mensagens de erro. Os pedidos não seguem redirecionamentos, e `LLM_API_URL` precisa usar HTTPS, exceto em endereços locais.
- Pela API compatível, não há como desligar o raciocínio de modelos que pensam antes de responder, e esse raciocínio consome o limite de tokens. Com o limite de 1000 tokens usado no Ollama, o `qwen3:8b` servido pelo `/v1` do próprio Ollama devolveu o JSON cortado. O provedor hospedado usa 4096 tokens e trata `finish_reason: length` com uma mensagem própria.
- A taxa de rejeição medida no 0002 vale só para o `qwen3:8b`. Cada modelo hospedado precisa ser avaliado contra a mesma validação.

## Referências

- [0002](0002-llm-local-com-ollama.md), substituída por esta decisão.
- Constituição: princípios V (segredos) e VI (funcionamento sem LLM) e restrições técnicas ("provedor intercambiável").
- README, seção "Escolha o provedor de LLM".
- Testes em [tests/test_llm.py](../../tests/test_llm.py).
