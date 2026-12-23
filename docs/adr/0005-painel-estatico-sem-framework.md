# 0005. Painel estático em JavaScript puro, com regras no Python

- **Status**: Aceita
- **Data**: 2026-12-23

## Contexto

O projeto precisa de uma interface para sincronizar o catálogo, navegar pelos produtos por categoria, ver as métricas e consultar o histórico de relatórios. O volume é pequeno (cerca de 20 produtos e quatro categorias), e o foco do projeto é o pipeline de dados, não o front-end.

O projeto não tem ferramenta de teste para JavaScript. A constituição exige testes automatizados para comportamento novo e pede que novas dependências sejam justificadas por uma necessidade concreta.

## Decisão

- **HTML, CSS e JavaScript puros**, sem framework, sem bibliotecas de terceiros e sem etapa de build, em [src/static/](../../src/static/).
- **O FastAPI serve o painel** em `GET /` e os arquivos em `/static`, no mesmo processo e na mesma origem da API.
- **Roteamento pelo hash do endereço**: `#insights`, `#produtos` e `#produtos/<categoria>`. O hash é a única fonte do estado da navegação.
- **Regras de negócio no Python.** Ordenações, cálculos e critérios de desempate ficam no backend, com testes automatizados. O JavaScript só apresenta e filtra os dados que recebe. A ordem dos produtos por avaliação, por exemplo, é calculada em `transform.order_by_rating`, e o painel apenas a preserva.
- **Roteiro manual para o painel.** Enquanto não houver ferramenta de teste de front-end, o comportamento do painel é verificado por um roteiro no `quickstart.md` de cada funcionalidade.

## Alternativas consideradas

- **Framework de SPA (React, Vue ou Svelte)**: traria Node, um build e várias dependências para um painel de poucas telas.
- **Templates renderizados no servidor (Jinja)**: cada troca de categoria seria uma nova requisição, e o painel já consome a API em JSON.
- **History API (`pushState`) em vez do hash**: endereços mais limpos, mas exigiria uma rota de fallback no servidor para cada caminho.
- **Regras no JavaScript, com Jest ou Vitest**: daria cobertura ao front-end, ao custo de uma cadeia de ferramentas nova sem necessidade concreta.

## Consequências

- O painel não tem dependências nem build: basta iniciar o servidor. Não há CORS a configurar, porque painel e API estão na mesma origem.
- Endereços de categoria podem ser salvos e compartilhados, e voltar e avançar funcionam sem mudar o servidor.
- A lógica que importa fica coberta por `unittest`, sem banco e sem navegador.
- O JavaScript não tem teste automatizado. Regressões no painel só aparecem pelo roteiro manual, que precisa ser executado antes de concluir cada mudança.
- A filtragem no navegador funciona porque o catálogo é pequeno e carregado uma única vez. Com milhares de produtos, seria preciso paginar e filtrar no servidor.
- Se o painel crescer muito, a ausência de componentes e de um sistema de estado vai pesar. Esse é o ponto para reavaliar um framework, num novo ADR.
- Os nomes das categorias em português aparecem tanto em `src/static/dashboard.js` quanto em `src/analyze.py`, e precisam ser mantidos em sincronia à mão.

## Referências

- Commits `49a2cb0` (painel via FastAPI), `f7daf70` (menu lateral) e `1a89bbb` (páginas por categoria).
- [specs/001-category-pages-gold-theme/research.md](../../specs/001-category-pages-gold-theme/research.md), seções 1, 3 e 4.
- Constituição, princípios I e VII.
