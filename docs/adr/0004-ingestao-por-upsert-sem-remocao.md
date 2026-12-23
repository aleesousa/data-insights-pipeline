# 0004. Ingestão por upsert, sem remover produtos

- **Status**: Aceita
- **Data**: 2026-12-17

## Contexto

A ingestão baixa o catálogo inteiro da Fake Store a cada sincronização. A sincronização pode ser disparada pelo painel, pela API ou por script, e pode ser repetida quantas vezes o usuário quiser. É preciso decidir o que acontece com os produtos que já estão no banco: os que voltam na nova resposta e os que deixaram de vir.

A fonte é externa e pode responder de forma inesperada, com uma lista vazia, um item malformado ou uma resposta parcial.

## Decisão

- **Upsert pelo ID da fonte.** Cada produto é inserido ou atualizado com `INSERT ... ON CONFLICT (id) DO UPDATE`, usando o `id` da Fake Store como chave primária.
- **Nada é removido.** Produtos ausentes numa importação posterior permanecem no banco.
- **Resposta inválida não altera o banco.** Uma lista vazia ou um produto malformado gera `CatalogError` antes de qualquer gravação, e a API responde HTTP 502. A gravação acontece numa única transação.
- **Ordem fixa de gravação.** As linhas são ordenadas pelo ID antes do upsert, para que importações concorrentes travem as linhas na mesma ordem e não entrem em deadlock.
- **Uma operação por vez na API.** Um bloqueio em memória impede importações e gerações simultâneas, o que exige rodar o servidor com um único worker.

## Alternativas consideradas

- **Apagar e recriar a tabela a cada importação**: espelha a fonte com exatidão, mas uma resposta parcial ou com defeito apagaria o catálogo.
- **Sincronização completa, removendo os ausentes**: mesmo risco, em menor escala. Um produto sumido por falha da fonte desapareceria do banco e das métricas.
- **Remoção lógica (coluna `last_seen_at` ou `active`)**: permitiria distinguir produtos atuais de antigos. Não há hoje uma necessidade concreta (constituição, princípio I), e a Fake Store tem um catálogo estável.
- **Ignorar conflitos (`DO NOTHING`)**: mudanças de preço e de nota na fonte nunca chegariam ao banco.

## Consequências

- Reimportar é sempre seguro: não duplica registros e não perde dados por uma falha da fonte.
- Preços, notas e demais campos são atualizados a cada sincronização.
- Um produto removido da fonte continua no banco e entra nas métricas e nos relatórios. Se a fonte passar a remover produtos com frequência, será preciso adotar a remoção lógica.
- Trocar `API_URL` por outra fonte com IDs que coincidem com os atuais sobrescreveria produtos diferentes com o mesmo ID. A troca de fonte deve partir de um banco limpo.
- O bloqueio em memória só vale dentro de um processo. Com vários workers ou réplicas, ele deixaria de proteger contra operações simultâneas.

## Referências

- Constituição, princípio II ("upsert pelo ID da fonte").
- [src/ingest.py](../../src/ingest.py): `fetch_data` e `load_to_db`.
- [src/api.py](../../src/api.py): `exclusive_run`.
- README, seção "Como funciona".
