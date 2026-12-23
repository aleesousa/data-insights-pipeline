# Especificação da funcionalidade: Páginas por categoria, ordenação por avaliação e tema branco e dourado

**Branch da funcionalidade**: nenhuma criada (trabalho iniciado em `main`)

**Criada em**: 2026-12-23

**Status**: Rascunho

**Entrada**: descrição do usuário: "Pagina é separada por categoria e filtros por categorias, me cada pagina as produtos se iniciam por melhores avaliacoes, a cor do site deve ser alterado para um design mais atual com cores como branco e dourado"

## Cenários de usuário e testes *(obrigatório)*

### História 1 - Navegar pelo catálogo em páginas por categoria (Prioridade: P1)

Quem visita o painel quer abrir uma página só com os produtos de uma categoria, como Eletrônicos ou Joias, em vez de ver o catálogo inteiro misturado. A navegação mostra uma entrada para cada categoria do catálogo e uma entrada "Todas as categorias". Ao escolher uma categoria, a página exibe apenas os produtos dela, com o nome da categoria no título e a quantidade de produtos.

**Por que esta prioridade**: é a mudança de organização central pedida. Sem ela, os outros itens continuam aplicados a uma lista única.

**Teste independente**: com o catálogo sincronizado, escolher cada categoria na navegação e conferir que a página mostra o nome da categoria, a contagem correta e somente os produtos dela.

**Cenários de aceite**:

1. **Dado** um catálogo com 4 categorias, **quando** a pessoa abre a área de produtos, **então** a navegação mostra "Todas as categorias" e uma entrada para cada uma das 4 categorias, com o nome em português.
2. **Dado** a página de produtos aberta, **quando** a pessoa escolhe "Eletrônicos", **então** a página passa a exibir o título "Eletrônicos", a quantidade de produtos da categoria e apenas esses produtos.
3. **Dado** a página de uma categoria aberta, **quando** a pessoa recarrega o navegador ou compartilha o endereço, **então** a mesma categoria é exibida novamente.
4. **Dado** a página de uma categoria aberta, **quando** a pessoa usa os botões voltar e avançar do navegador, **então** o painel alterna entre as categorias visitadas.
5. **Dado** a página de uma categoria aberta, **quando** a pessoa digita um termo na busca por nome, **então** a lista é filtrada pelo termo dentro daquela categoria.

---

### História 2 - Ver primeiro os produtos mais bem avaliados (Prioridade: P1)

Em qualquer página de produtos, seja de uma categoria ou de todas, a pessoa quer ver primeiro os produtos com as maiores notas, para encontrar rapidamente os itens mais bem recebidos.

**Por que esta prioridade**: foi pedida junto com a separação por categoria e muda o que a pessoa vê primeiro em toda página de produtos. Pode ser entregue sozinha, sobre a lista atual.

**Teste independente**: abrir qualquer página de produtos e conferir que as notas aparecem em ordem decrescente, com empates e produtos sem nota tratados pelas regras abaixo.

**Cenários de aceite**:

1. **Dado** uma categoria com produtos de notas 4,7, 3,9 e 4,1, **quando** a página é aberta, **então** os produtos aparecem na ordem 4,7, 4,1 e 3,9.
2. **Dado** dois produtos com a mesma nota, **quando** a página é aberta, **então** aparece primeiro o que tem mais avaliações e, persistindo o empate, o de menor ID da fonte.
3. **Dado** um produto sem nota, **quando** a página é aberta, **então** ele aparece depois de todos os produtos com nota.
4. **Dado** uma busca por nome ativa, **quando** os resultados são exibidos, **então** eles mantêm a mesma ordem por avaliação.

---

### História 3 - Usar o painel com um visual branco e dourado (Prioridade: P2)

A pessoa quer um painel com aparência mais atual, com base branca e destaques dourados, em vez da paleta verde-escura de hoje. A mudança vale para todo o painel: navegação, cabeçalhos, botões, cartões de produto, indicadores, gráfico de categorias e relatórios.

**Por que esta prioridade**: melhora a percepção do produto, mas não muda o que a pessoa consegue fazer. Pode ser entregue depois das histórias 1 e 2.

**Teste independente**: percorrer a visão geral e as páginas de produtos e conferir que fundos, navegação e superfícies usam branco ou tons claros, que os destaques usam dourado e que nenhum elemento da paleta verde anterior permanece.

**Cenários de aceite**:

1. **Dado** qualquer tela do painel, **quando** ela é exibida, **então** o fundo e as superfícies são brancos ou de tons claros e neutros, e os destaques usam dourado: item de navegação ativo, botões principais, ícones dos indicadores, barras do gráfico e estrelas de avaliação.
2. **Dado** qualquer texto do painel, **quando** ele é exibido, **então** o contraste com o fundo atende ao nível AA de acessibilidade (4,5:1 para texto comum e 3:1 para texto grande e ícones).
3. **Dado** a navegação por teclado, **quando** um elemento recebe foco, **então** o indicador de foco é claramente visível no novo tema.
4. **Dado** uma tela estreita, de celular, **quando** o painel é aberto, **então** o novo tema e a navegação por categorias continuam legíveis e utilizáveis.

---

### Casos de borda

- **Catálogo vazio**: a navegação mostra apenas "Todas as categorias", e a página exibe o aviso atual convidando a sincronizar o catálogo.
- **Endereço com categoria inexistente** (removida, digitada errado ou de um link antigo): o painel abre "Todas as categorias" e informa que a categoria não foi encontrada.
- **Categoria nova sem tradução para o português**: a entrada aparece na navegação com o nome original da fonte.
- **Busca sem resultados dentro de uma categoria**: a página informa que nenhum produto da categoria corresponde ao termo.
- **Sincronização durante a navegação**: após sincronizar, a navegação e a lista são atualizadas, e a pessoa continua na categoria em que estava, se ela ainda existir.
- **Falha ao carregar produtos** (banco indisponível): a página exibe a mensagem de erro atual em português, sem quebrar a navegação nem a visão geral.
- **Todos os produtos sem nota**: a lista segue o ID da fonte em ordem crescente.

## Requisitos *(obrigatório)*

### Requisitos funcionais

- **FR-001**: O painel MUST oferecer uma página de produtos para cada categoria existente no catálogo e uma página "Todas as categorias".
- **FR-002**: A lista de categorias da navegação MUST ser derivada dos produtos armazenados, sem lista fixa, e MUST exibir os nomes em português quando houver tradução.
- **FR-003**: Cada página de categoria MUST exibir o nome da categoria como título, a quantidade de produtos exibidos e somente os produtos daquela categoria.
- **FR-004**: A categoria selecionada MUST fazer parte do endereço da página, de modo que recarregar, compartilhar o link e usar voltar e avançar no navegador preservem a categoria.
- **FR-005**: A busca por nome MUST continuar disponível e MUST filtrar dentro da categoria aberta.
- **FR-006**: A pessoa MUST poder trocar de categoria tanto pela navegação quanto pelo filtro de categoria da página de produtos, e os dois controles MUST indicar sempre a mesma categoria ativa.
- **FR-007**: Em toda página de produtos, os produtos MUST ser ordenados por nota decrescente. O desempate é feito pela quantidade de avaliações, em ordem decrescente, e depois pelo ID da fonte, em ordem crescente. Produtos sem nota MUST aparecer por último, ordenados pelo ID da fonte.
- **FR-008**: A ordenação MUST ser determinística: o mesmo catálogo e a mesma busca MUST produzir sempre a mesma ordem.
- **FR-009**: O endereço de uma categoria inexistente MUST levar a "Todas as categorias", com um aviso em português.
- **FR-010**: O painel MUST adotar uma identidade visual com base branca e destaques dourados em todas as telas, substituindo a paleta atual.
- **FR-011**: Todas as combinações de texto e fundo e todos os ícones informativos do novo tema MUST atender ao contraste AA, e o foco do teclado MUST continuar visível.
- **FR-012**: Todos os textos novos da interface (títulos de categoria, avisos e rótulos) MUST estar em português do Brasil.
- **FR-013**: A navegação por categoria, a ordenação e o novo tema MUST funcionar com o modelo de IA desligado.
- **FR-014**: As métricas da visão geral MUST continuar abrangendo todo o catálogo, independentemente da categoria aberta.
- **FR-015**: O README MUST ser atualizado para descrever a navegação por categoria e a ordem por avaliação.

### Entidades principais

- **Produto**: item do catálogo já existente, com título, categoria, preço, imagem, nota (opcional) e quantidade de avaliações. Esta funcionalidade não adiciona atributos.
- **Categoria**: agrupamento derivado do campo de categoria dos produtos, com o nome da fonte e o nome exibido em português.

## Critérios de sucesso *(obrigatório)*

### Resultados mensuráveis

- **SC-001**: A partir de qualquer tela do painel, a pessoa chega à página de uma categoria específica com no máximo 2 cliques.
- **SC-002**: Em 100% das páginas de produtos, o primeiro produto exibido tem a maior nota entre os produtos da página.
- **SC-003**: Abrir um link de categoria salvo exibe a mesma categoria em 100% dos casos em que ela ainda existe.
- **SC-004**: 100% dos pares de texto e fundo verificados no novo tema atendem ao contraste AA.
- **SC-005**: Nenhuma cor da paleta verde anterior permanece visível nas telas do painel.
- **SC-006**: A troca de categoria exibe a nova lista sem espera perceptível para a pessoa, em menos de 1 segundo com o catálogo atual.

## Premissas

- "Página separada por categoria" significa uma visualização própria para cada categoria, com endereço próprio, dentro do painel atual. Não é um site separado nem uma paginação numérica.
- "Melhores avaliações" significa a nota média do produto. A quantidade de avaliações serve apenas como critério de desempate.
- O catálogo continua vindo da Fake Store API (20 produtos e 4 categorias), por isso não há paginação dentro de cada categoria.
- O "dourado" é usado como cor de destaque. Para textos sobre branco, usa-se um tom de dourado mais escuro ou texto escuro, porque o dourado claro sobre branco não atinge o contraste AA.
- A visão geral (métricas, gráfico, ranking e relatórios) mantém o conteúdo atual e recebe apenas o novo tema.
- Não há mudanças no banco de dados nem na ingestão. A funcionalidade se limita à apresentação dos dados já armazenados.
- O painel não tem modo escuro hoje, e esta funcionalidade não cria um.
