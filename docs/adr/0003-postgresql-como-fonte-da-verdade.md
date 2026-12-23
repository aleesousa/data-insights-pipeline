# 0003. PostgreSQL como fonte da verdade, com RLS e acesso direto pelo backend

- **Status**: Aceita
- **Data**: 2026-12-17

## Contexto

O pipeline guarda dois tipos de dado: o catálogo importado da Fake Store e o histórico de relatórios gerados. As métricas precisam ser recalculadas a qualquer momento sobre o catálogo atual, e cada relatório precisa continuar consultável depois de gerado.

O projeto deve funcionar tanto com um PostgreSQL local quanto com o Supabase. Um banco no Supabase fica exposto na internet e, por padrão, também acessível pela API de dados do Supabase (PostgREST), com as chaves públicas do projeto.

## Decisão

- **O PostgreSQL é a fonte da verdade** para produtos e relatórios. Os arquivos em `data/raw/` são cópias auxiliares, geradas durante a execução e ignoradas pelo Git.
- **Um único esquema idempotente** em [sql/schema.sql](../../sql/schema.sql), com `CREATE TABLE IF NOT EXISTS`. Aplicá-lo de novo sobre um banco existente não falha nem perde dados.
- **Duas formas de conexão.** `DATABASE_URL`, quando preenchida, tem precedência e usa `sslmode=require` por padrão. Sem ela, valem as variáveis `DB_*` da instalação local.
- **RLS ativa, sem políticas.** As tabelas `products` e `insight_reports` têm segurança em nível de linha ativada e nenhuma política. Os papéis usados pela API de dados do Supabase ficam sem acesso às linhas.
- **O backend acessa o banco diretamente** com psycopg2, usando o usuário dono das tabelas, que não é afetado pela RLS. Todo acesso aos dados passa pelo FastAPI.

## Alternativas consideradas

- **Arquivos JSON ou SQLite**: mais simples de configurar, mas não atendem ao uso com o Supabase e não oferecem histórico consultável por vários clientes.
- **Acessar o Supabase pelo cliente (supabase-js) com políticas de RLS**: tiraria trabalho do backend, mas espalharia regras de acesso entre o banco e o navegador. O painel só precisa ler o que a API já entrega.
- **Ferramenta de migração (Alembic ou migrações do Supabase)**: útil com muitas versões de esquema. Com duas tabelas, um arquivo idempotente basta (constituição, princípio I).
- **ORM**: as consultas são poucas e simples. SQL direto evita uma dependência.

## Consequências

- O pipeline pode ser reexecutado em qualquer ambiente sem medo de duplicar dados ou quebrar o esquema.
- A RLS sem políticas fecha a API de dados do Supabase por padrão. Se algum dia o painel precisar ler direto do Supabase, será preciso criar políticas explícitas.
- O aplicativo precisa usar a conexão do usuário que criou as tabelas. Com outro usuário sem privilégio de ignorar a RLS, as consultas voltam vazias.
- Mudanças de esquema precisam ser escritas de forma idempotente (`ALTER ... IF NOT EXISTS` ou equivalente), já que não há controle de versão do esquema. Tabelas antigas, como `sales`, podem continuar em bancos de instalações anteriores.
- Os relatórios são guardados como Markdown pronto, sem ligação com os produtos. Cada relatório registra a análise do momento em que foi gerado, mesmo que o catálogo mude depois.

## Referências

- Commit `f743ffb` (integração ao Supabase).
- Constituição, princípios II e V.
- [sql/schema.sql](../../sql/schema.sql) e [src/db.py](../../src/db.py).
- README, seção "Configure o PostgreSQL".
