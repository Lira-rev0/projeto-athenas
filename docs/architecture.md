# Arquitetura do Athenas

## Visão geral

Monorepo com uma aplicação web Next.js, uma API FastAPI e PostgreSQL em Docker. Backend e frontend têm ciclos de dependências próprios e podem ser desenvolvidos separadamente. O Compose reúne os três serviços para execução local.

```mermaid
flowchart LR
    User[Navegador] -->|HTTP| Web[Next.js / React]
    Web -->|Sessões e tarefas no servidor| API[FastAPI]
    API -->|SQLAlchemy + Psycopg| DB[(PostgreSQL / pgvector)]
    Migration[Alembic] -->|Versiona o schema| DB
    User <-->|Login e callback| Google[Google OpenID Connect]
    API -->|Troca do código e JWKS| Google
    API -. Consentimento de leitura .-> Workspace[Gmail e Google Calendar]
    API -. Ativação explícita .-> OpenAI[OpenAI]
```

O workspace reúne as consultas por proprietário no FastAPI. A interface recebe tarefas, contagens, eventos, mensagens, referências e o estado de cada fonte. As rotas de vínculo e consulta do assistente validam a sessão e a origem. A configuração de demonstração seleciona fontes sintéticas e um volume PostgreSQL dedicado. O ponto de entrada OIDC simulado pertence exclusivamente aos testes.

| API do workspace | Comportamento |
| --- | --- |
| `POST /auth/demo` | Verifica a origem, cria uma visita sintética ou reutiliza a sessão de demonstração ativa |
| `GET /workspace` | Conta todas as tarefas abertas e vencidas do proprietário, ordena até dez tarefas por atenção e agrega eventos, mensagens e briefing |
| `PUT /workspace/messages/{mensagem}/tasks/{tarefa}` | Confere se a mensagem está acessível e se a tarefa pertence ao usuário. Repetir a associação preserva um único vínculo |
| `DELETE /workspace/messages/{mensagem}/tasks/{tarefa}` | Remove a referência daquele proprietário. A exclusão da tarefa também remove seus vínculos |
| `POST /workspace/assistant` | Recebe pergunta e opção de usar OpenAI. Retorna modo, texto, referências navegáveis e lacunas de contexto |

A migration `0005_workspace` cria os registros de visita e a chave estrangeira composta entre vínculo e tarefa. A `0006_connectors` separa credenciais criptografadas e tentativas de consentimento das sessões de login. Os cookies da demonstração têm nomes próprios, pois navegadores compartilham cookies entre portas do mesmo host.

A revisão `0007_chat_selection` guarda as conversas selecionadas por proprietário e acrescenta origem e conversa aos vínculos. A seleção é serializada com desconexões. A associação de uma mensagem de Chat verifica novamente a seleção sob bloqueio compartilhado antes da gravação. Deste modo, a remoção de uma conversa também limpa seus vínculos sob concorrência. Cada fonte tem autorização própria. A revogação confirmada pelo Google abrange todos os escopos do projeto.

## Frontend

Next.js App Router funciona como backend para o frontend (BFF). O navegador usa a mesma origem para login, callback, logout e tarefas. O Next.js encaminha as operações de autenticação e os cookies do Athenas ao FastAPI pela rede interna. As rotas do Next.js encaminham separadamente cada `Set-Cookie` e o redirecionamento gerado pelo FastAPI. Esse desenho reaproveita a integração das Server Actions e centraliza validação de identidade, emissão de sessões e autorização no FastAPI.

`/login` mostra o botão do Google quando há configuração completa. A página de tarefas e as Server Actions consultam `GET /auth/session` antes de carregar dados ou processar o formulário. Uma resposta `401` direciona o visitante ao login. Um erro de conexão exibe uma mensagem de indisponibilidade. Os componentes da Fase 3 atendem à criação, edição, mudança de status e exclusão.

As consultas de saúde e tarefas ocorrem no servidor, sem cache e com timeout. Server Actions enviam as mutações à API e revalidam a página após sucesso. Componentes interativos tratam formulário, estado pendente, mensagens e alteração de status. O frontend permanece acessível quando a API está indisponível, distinguindo falha de carga de lista vazia sem expor detalhes internos. O indicador `/health` não comprova a saúde do banco; existe um endpoint específico para isso.

O prazo do formulário usa horário local do navegador e é convertido para ISO UTC antes do envio. A API exige timezone explícito, e a exibição usa o fuso do navegador após hidratação, com UTC explícito no HTML inicial. O servidor Next.js não interpreta uma data local como se pertencesse ao seu próprio fuso.

A edição ocorre na própria lista, com labels explícitos e ações de salvar/cancelar. Compartilha campos e validação com a criação e usa o PATCH existente: apenas campos alterados são enviados, e `null` limpa descrição e prazo. Alterações de outros campos não arredondam nem reconvertem o prazo original.

Os parâmetros `status`, `priority`, `page` e `page_size` ficam na URL. A página valida esses parâmetros antes de consultar a API, e os links preservam a combinação ao paginar. Aplicar ou limpar filtros volta à primeira página. Páginas acima do total são redirecionadas para a última disponível, inclusive após exclusões ou edições que removam a última tarefa da consulta. Não há infinite scroll nem estado paralelo de consulta em armazenamento local.

`API_BASE_URL` é uma variável do servidor. Em Docker ela aponta para `http://backend:8000`; fora dele, o padrão é `http://127.0.0.1:8000`. O navegador não precisa resolver nomes de serviços Docker. Não há necessidade de CORS nesta etapa, pois a consulta é feita entre os servidores.

## Backend

O painel consulta `GET /tasks/summary` no servidor, em paralelo com a lista paginada. Uma consulta agrupa as tarefas por status após restringir pelo UUID do proprietário autenticado. Status sem tarefas recebem zero. Ao selecionar um contador, o Next.js abre a primeira página daquele status e limpa o filtro de prioridade para que o total exibido corresponda à lista.

FastAPI organiza a aplicação em:

- `app/main.py`: criação da aplicação e ciclo de vida do engine.
- `app/api/routes`: endpoints HTTP de saúde, autenticação e tarefas.
- `app/api/auth.py`: dependência de identidade exigida pelas rotas de tarefas.
- `app/core/config.py`: configuração validada com Pydantic Settings.
- `app/db`: engine, sessão por request e metadata usado pelo Alembic.
- `app/models/task.py`: persistência SQLAlchemy da tarefa e enums explícitos.
- `app/models/user.py`: usuário local e vínculo com a identidade estável do Google.
- `app/models/auth.py`: tentativas de login e sessões persistidas.
- `app/services/google_oidc.py`: autorização, troca de código e validação de ID token com PyJWT.
- `app/services/auth.py`: consumo atômico da tentativa, associação com o usuário e gerenciamento de sessões.
- `app/schemas/task.py`: contratos de criação, atualização, leitura e página com Pydantic.
- `app/services/tasks.py`: operações de criação, busca, filtros, paginação, atualização parcial e exclusão.

As rotas usam funções síncronas, executadas pelo FastAPI fora do loop assíncrono, com o driver Psycopg 3 e SQLAlchemy 2.x. A carga inicial não justifica duplicar complexidade com sessões assíncronas. O engine é criado no startup, conecta sob demanda e é descartado no shutdown.

`/health` é liveness, independente do banco. `/health/database` executa `SELECT 1` e retorna 503 em falhas SQLAlchemy. Há limites de tempo para conexão, espera pelo pool e execução da consulta. Erros de conexão não são reproduzidos na resposta ou nos logs da rota, pois podem conter informações sensíveis.

As operações de tarefas ficam em um serviço de funções explícitas que recebe a sessão SQLAlchemy. As rotas validam contratos e tratam HTTP; o serviço manipula o modelo. Não há repositório genérico, unidade de trabalho customizada ou infraestrutura de eventos.

Cada request de tarefas recebe uma sessão e uma transação. A dependency usa `scope="function"`: o commit termina antes de enviar uma resposta de sucesso, inclusive quando o banco falha no commit. Exceções provocam rollback; o contexto sempre fecha a sessão e devolve a conexão ao pool. O serviço usa flush/refresh para obter defaults do banco, e as rotas materializam os contratos de resposta durante a sessão. Erros SQLAlchemy retornam 503 sanitizado, sem parâmetros SQL ou credenciais.

O domínio usa UUID, título obrigatório de até 200 caracteres, descrição opcional de até 5.000, quatro status e quatro prioridades. Não existem transições artificiais entre status. Campos omitidos em PATCH permanecem intactos, enquanto `null` limpa somente descrição e prazo. Campos somente de leitura são rejeitados.

`GET /tasks` retorna `{items, total, page, page_size}`. `page` começa em 1 e aceita até 2.147.483.647. `page_size` tem padrão 10 e limite de 1 a 100. O serviço usa o mesmo escopo de proprietário e filtros de status e prioridade no `COUNT` e na busca com `LIMIT/OFFSET`, ordenada por `created_at DESC, id DESC`. Páginas sem resultados mantêm o total e retornam itens vazios. Parâmetros inválidos recebem `422`.

Offset atende ao volume desta fase. A ordem é determinística, mas alterações concorrentes podem deslocar itens entre páginas. A contagem e a busca usam o isolamento padrão do PostgreSQL, com um snapshot por instrução.

### Identidade e autorização

`get_current_user` autentica todas as rotas `/tasks` e `GET /auth/session`. A dependência valida o formato do cookie, deriva seu hash e consulta a sessão ativa e o usuário no PostgreSQL. Sem credencial válida, o FastAPI devolve `401`. Nas mutações autenticadas, o FastAPI exige o cabeçalho `Origin` exatamente igual a `WEB_ORIGIN`. `/health` e `/health/database` continuam públicos.

Todo serviço de tarefas recebe o UUID local do usuário. A criação grava `owner_id` a partir desse UUID. Os schemas Pydantic rejeitam `owner_id` ou `user_id` no corpo das gravações. Listagens, filtros e contagem usam o predicado de proprietário. Detalhe, edição e exclusão buscam pelo par `(id, owner_id)` e retornam o mesmo `404` para tarefas alheias, sem dono ou inexistentes. Edição e exclusão bloqueiam a linha encontrada até o fim da transação para manter a titularidade verificada durante a escrita.

O isolamento é aplicado pelo backend nas consultas SQLAlchemy. As constraints do banco garantem integridade referencial e propriedade em gravações. Processos com acesso SQL direto devem ter privilégios controlados.

### Login e sessão

| Endpoint do FastAPI | Responsabilidade |
| --- | --- |
| `GET /auth/status` | Informa se o login com Google está configurado |
| `POST /auth/google` | Exige a origem da aplicação e inicia a autorização |
| `GET /auth/google/callback` | Consome a tentativa, troca o código e emite a sessão |
| `GET /auth/session` | Retorna UUID, e-mail e nome da sessão válida |
| `POST /auth/logout` | Exige a origem da aplicação, revoga a sessão apresentada e limpa os cookies |

1. A entrada começa com um POST de mesma origem. O backend gera dois valores independentes de 256 bits para o `state` e o cookie de tentativa. Armazena seus hashes em `oauth_attempts`, por cinco minutos. Deriva o `code_verifier` e o `nonce` com entradas distintas e envia o desafio PKCE S256 ao Google com os escopos `openid email profile`.
2. O callback exige o `state` associado ao cookie do navegador e exclui atomicamente a tentativa antes de trocar o código. Uma falha de rede, rejeição do token ou callback repetido exige uma nova tentativa. A URI cadastrada é derivada de `WEB_ORIGIN`.
3. O FastAPI troca o código por HTTPS. PyJWT verifica a assinatura RS256 com as chaves públicas do Google e valida emissor, audiência, expiração e emissão. O FastAPI verifica `nonce`, `azp` quando presente, `sub` e e-mail verificado. Os tokens do Google são descartados após a validação.
4. Um upsert por `google_sub` atualiza o e-mail verificado e o nome no mesmo UUID local. Quando o nome está ausente, a interface mostra o e-mail. Identidades distintas com e-mail igual continuam separadas.
5. O backend entrega um token aleatório de 256 bits em cookie `HttpOnly`, `SameSite=Lax`, sem `Domain` e com `Path=/`. Em HTTPS, inclui `Secure` e o prefixo `__Host-` nos dois cookies. O banco guarda SHA-256 do token, UUID do usuário, expiração e data de revogação. A sessão expira em oito horas por padrão, sem renovação automática.
6. Um novo login gera outro token e revoga o que estava no navegador. O logout grava a revogação antes de responder e remove os cookies. Cada requisição protegida consulta o banco. As respostas da API de autenticação e tarefas usam `Cache-Control: no-store`.

## PostgreSQL, pgvector e migrations

PostgreSQL 17 usa a [imagem do pgvector](https://github.com/pgvector/pgvector), com a versão da extensão fixada no Compose. O volume nomeado preserva os dados entre execuções. Nenhuma instalação de banco no host é necessária.

Alembic é o responsável pelas mudanças no banco. A primeira migration permanece intacta e habilita `vector`. A segunda cria `tasks`: UUID, textos limitados, enums representados como `VARCHAR` com `CHECK` e datas `TIMESTAMP WITH TIME ZONE`. A opção por constraints mantém o pequeno conjunto explícito sem exigir o ciclo de vida de tipos ENUM nativos. O prazo aceita nulo; criação e atualização possuem defaults de banco, e a atualização pela aplicação renova `updated_at`. Não há trigger para alterações SQL externas.

Os modelos são importados pelo ambiente Alembic para descoberta no autogenerate. O downgrade de `0002` remove somente `tasks`. O pgvector permanece habilitado para uso futuro.

A revisão `0003_add_task_ownership` cria `users` e vincula as tarefas ao UUID local com `tasks.owner_id → users.id`. A relação é de um usuário para várias tarefas. A FK usa `ON DELETE RESTRICT` para impedir a exclusão de usuários com tarefas. O índice composto `(owner_id, created_at DESC, id DESC)` atende ao escopo e à ordenação da listagem.

| Campo de `users` | Regra |
| --- | --- |
| `id` | Chave primária UUID gerada automaticamente |
| `email` | Obrigatório, até 254 caracteres, com uma arroba e sem espaços. É um atributo de perfil mutável e pode se repetir |
| `display_name` | Opcional, até 200 caracteres e com ao menos um caractere não branco quando presente |
| `google_sub` | Opcional até a vinculação. ASCII imprimível sem espaços, até 255 caracteres. Unicidade indexada e sensível a maiúsculas e minúsculas |
| `created_at`, `updated_at` | Timestamps com timezone, defaults no banco e atualização de `updated_at` em gravações pelo SQLAlchemy |

A revisão `0004_auth_sessions` adiciona `oauth_attempts` e `auth_sessions`. A sessão referencia `users.id` com `ON DELETE CASCADE`. Os índices de expiração apoiam a limpeza de registros vencidos em novas tentativas e logins. O downgrade encerra as sessões ao remover essas tabelas e preserva usuários e tarefas.

### Dados legados

Ao atualizar de `0002`, o banco preserva conteúdo, UUIDs e timestamps das tarefas existentes, com `owner_id` nulo. A coluna aceita nulo no schema para acomodar essas linhas. O PostgreSQL aplica `CHECK (owner_id IS NOT NULL) NOT VALID` a novas inserções e atualizações, sem validar retrospectivamente as linhas antigas. Um banco novo segue a mesma regra e começa sem tarefas legadas.

Qualquer atribuição futura deve ser feita por um operador, após verificar a titularidade, em uma transação que atualize somente os UUIDs confirmados com `owner_id IS NULL` para o UUID local verificado. Linhas cuja titularidade for desconhecida ficam preservadas e inacessíveis pela API. Depois de resolver todas as linhas legadas, uma migration futura poderá validar a constraint e converter a coluna em `NOT NULL`.

O downgrade de `0003` preserva as colunas da Fase 3 e remove `users`, os vínculos de propriedade e suas constraints. A reversão é testada somente em ambiente descartável. Ao retornar à aplicação da Fase 3, vale a regra de acesso global daquela versão.

Os testes sem banco validam autenticação obrigatória, contratos e gerenciamento da sessão. A integração opt-in (`ATHENAS_RUN_INTEGRATION=1`) aplica as migrations em schemas temporários no PostgreSQL real e aponta a engine para o schema via `schema_translate_map`. Ela exercita duas identidades fictícias, filtros e totais por proprietário, rollback da transação quando o PostgreSQL falha no commit e upgrade/downgrade com dados legados. Os testes de saúde e extensão usam o banco configurado.

As credenciais vêm do ambiente, com exemplos fictícios. A URL de conexão é construída por `URL.create`, que trata caracteres especiais. A senha usa `SecretStr` para não aparecer na representação da configuração.

O usuário criado pela imagem PostgreSQL é suficiente para habilitar a extensão no ambiente local. Em uma futura implantação, separar o usuário de migrations do usuário da aplicação e conceder apenas os privilégios necessários.

## Containers e desenvolvimento

- O banco possui healthcheck e volume persistente.
- O backend aguarda o banco, aplica migrations e inicia a API. Seu healthcheck usa `/health/database`, portanto valida a conexão real.
- O frontend aguarda o backend. A imagem usa o build standalone do Next.js.
- Backend e frontend executam com usuários sem privilégios de root.
- As portas publicadas ficam limitadas a `127.0.0.1`.
- Lockfiles são usados em instalações verificadas (`--locked` e `--frozen-lockfile`).

Aplicar migrations no comando de entrada do backend mantém o Compose local com três serviços. Isso pressupõe uma única instância do backend nesta fase. Uma futura implantação com réplicas deve executar migrations como uma etapa separada.

Para editar com recarga automática, execute apenas o banco no Docker, uvicorn e Next.js localmente. Não é necessário manter volumes de dependências entre host Windows e containers Linux.

O build limita o paralelismo a dois workers e usa threads com a API do TypeScript.
Isso permite compilar em ambientes Windows que restringem a criação de processos
auxiliares, mantendo a checagem de tipos habilitada. Essas opções experimentais
devem ser reavaliadas ao atualizar o Next.js. O ESLint permanece em 9.39.5 porque
os plugins React/import/acessibilidade usados pelo Next.js ainda não suportam a
API do ESLint 10; a atualização depende dessa compatibilidade.

## Testes de navegador e CI

Playwright executa os cenários anônimos e autenticados em Chromium contra o build de produção, a API e PostgreSQL real. O override `compose.e2e.yaml` monta um módulo de teste que fornece autorização, troca de código com PKCE e JWKS com chave efêmera. O teste de expiração antecipa o vencimento da própria sessão por uma rota desse módulo. A imagem da API exclui os testes e o ponto de entrada normal carrega apenas `app.main:app`. `frontend/e2e/compose.env` fornece os valores fictícios da stack isolada.

O workflow `.github/workflows/ci.yml` tem jobs independentes para backend, frontend e E2E, executados em Pull Requests e pushes para `main`. Backend valida pytest sem banco, Ruff, formatação, divergências entre models e migrations com `alembic check` e integração real com PostgreSQL 17/pgvector após migrations. Frontend valida instalação pelo lockfile, ESLint, TypeScript e build. E2E sobe a stack de testes, instala Chromium, executa a suíte e publica diagnósticos de falha. Todos usam configurações fictícias; não exigem secrets nem fazem deploy.

## Validação dos provedores

As credenciais de login e de conectores têm finalidades distintas. Os testes dos adaptadores substituem o transporte do provedor. Uma validação de ponta a ponta com dados reais requer configuração, conta de teste e consentimento próprios. [Configuração OAuth e operação](google-oauth.md)
