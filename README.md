# Projeto Athenas

Uma aplicação em desenvolvimento para reunir tarefas, compromissos, mensagens e contexto de trabalho de lideranças em um único lugar. O objetivo é reduzir a fragmentação das informações e, futuramente, apoiar a organização e a priorização com um assistente conectado às fontes autorizadas pelo usuário.

O Athenas também é um projeto de portfólio: código legível, decisões justificadas, testes e uma execução local reproduzível têm prioridade sobre complexidade.

## Status: Fase 3 — maturidade do fluxo de tarefas e qualidade

- API REST de tarefas com criação, listagem paginada, filtros, detalhe, atualização parcial e exclusão.
- Interface para criar, editar todos os campos, alterar status e excluir tarefas, com filtros combináveis e paginação na URL.
- PostgreSQL em Docker, migrations versionadas e testes reais de persistência.
- Testes E2E com Playwright e CI com GitHub Actions para backend, frontend e navegação.
- Endpoints de saúde preservados: `GET /health` e `GET /health/database`.
- Nenhuma integração externa implementada; pgvector permanece somente como extensão habilitada.

Esta base é destinada ao desenvolvimento local. Autenticação, HTTPS, gestão de segredos e credenciais de banco com privilégios restritos serão necessários antes de qualquer publicação. As portas do Compose são vinculadas a `127.0.0.1`.

## Arquitetura e stack

```mermaid
flowchart LR
    Browser[Navegador] --> Frontend[Next.js / React]
    Frontend -->|Saúde e tarefas pelo servidor| Backend[FastAPI]
    Backend -->|SQLAlchemy + Psycopg| Database[(PostgreSQL + pgvector)]
    Alembic[Alembic] -->|Migrations| Database
```

| Camada | Tecnologias |
| --- | --- |
| Backend | Python 3.13, FastAPI, Pydantic Settings, SQLAlchemy 2.x, Psycopg 3, Alembic |
| Frontend | Node.js 24, Next.js 16, React 19, TypeScript, pnpm |
| Banco | PostgreSQL 17 e pgvector 0.8.6 |
| Qualidade | pytest, Ruff, ESLint, TypeScript, Playwright e GitHub Actions |
| Execução | uv, Docker e Docker Compose |

Frontend e backend são projetos independentes dentro do monorepo, com dependências fixadas em `pnpm-lock.yaml` e `uv.lock`. Consulte as [decisões e o fluxo dos componentes](docs/architecture.md).

## Requisitos

Para executar tudo em containers:

- Git.
- Docker Engine e Docker Compose, ou Docker Desktop com WSL2 no Windows.
- Portas locais 3000, 8000 e 5432 disponíveis, ou alternativas no `.env`.

Para desenvolver e executar as verificações fora dos containers, também é preciso ter Python 3.13 disponível via uv, uv, Node.js 24 e pnpm 12.4.1. Não é necessária uma instalação local de PostgreSQL.

## Execução rápida com Docker

Na raiz do repositório, copie o exemplo de configuração:

```powershell
# PowerShell
Copy-Item .env.example .env
```

```sh
# Linux/macOS
cp .env.example .env
```

O exemplo contém somente valores fictícios de desenvolvimento. Preserve um `.env` existente; a cópia é necessária apenas na primeira execução. Depois:

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

O banco recebe um volume persistente. Depois que ele fica disponível, o backend executa `alembic upgrade head` antes de iniciar a API. O frontend aguarda a saúde do backend. O Compose usa builds de produção; alterações no código exigem rebuild.

| Endereço padrão | Resultado esperado |
| --- | --- |
| [localhost:3000](http://localhost:3000) | Interface de tarefas do Athenas |
| [localhost:8000/docs](http://localhost:8000/docs) | Documentação interativa da API |
| [localhost:8000/health](http://localhost:8000/health) | HTTP 200, `{"status":"ok"}` |
| [localhost:8000/health/database](http://localhost:8000/health/database) | HTTP 200, `{"status":"ok"}`, após consulta real ao banco |
| [localhost:8000/tasks](http://localhost:8000/tasks) | HTTP 200, página de tarefas (inicialmente `{"items":[],"total":0,"page":1,"page_size":10}`) |

Comandos úteis:

```sh
docker compose logs --tail=100 backend frontend database
docker compose exec backend alembic current
docker compose down
```

`down` preserva os dados. Não use `down --volumes` se quiser mantê-los. A alteração de `POSTGRES_PASSWORD` no `.env` não altera a senha de um banco já inicializado no volume; mantenha os valores consistentes.

## Desenvolvimento com recarga automática

Use este modo como alternativa ao Compose completo para evitar conflito de portas. Se os três serviços estiverem rodando, execute `docker compose down` primeiro. Com o `.env` da raiz preparado, inicie apenas o banco:

```sh
docker compose up -d --wait database
```

Em um terminal para o backend:

```sh
cd backend
uv sync --locked
uv run alembic upgrade head
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Em outro terminal, partindo da raiz:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

O backend lê o `.env` da raiz automaticamente. O frontend usa `http://127.0.0.1:8000` por padrão. Se a API estiver em outra porta, copie `frontend/.env.example` para `frontend/.env.local` e ajuste `API_BASE_URL`. Essa variável permanece no servidor e não é exposta ao navegador.

`BACKEND_PORT` e `FRONTEND_PORT` no `.env` configuram apenas as portas publicadas pelo Compose. No modo local, ajuste `--port` no uvicorn e use `pnpm dev --port 3001` se precisar de outras portas. O Compose conecta os serviços por seus nomes e portas internos.

## Testes e verificações

No diretório `backend`:

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run alembic upgrade head --sql
```

Os testes sem banco verificam saúde, configuração, contratos de tarefas e ciclo da sessão, incluindo falha no commit antes do envio da resposta. Os testes de integração são ignorados por padrão e aparecem como `skipped`, nunca como aprovados.

Com o banco disponível e as migrations aplicadas, execute a integração real a partir de `backend`:

```powershell
# PowerShell
$env:ATHENAS_RUN_INTEGRATION = "1"
uv run pytest -m integration
Remove-Item Env:ATHENAS_RUN_INTEGRATION
```

```sh
# Linux/macOS
ATHENAS_RUN_INTEGRATION=1 uv run pytest -m integration
```

A integração preserva as verificações de saúde e pgvector da Fase 1 e testa CRUD, edição e limpeza de campos, filtros, paginação, totais, ordenação, validação HTTP, timezone, constraints, commits visíveis por outra conexão e upgrade/downgrade da migration de tarefas. Cada teste de tarefas aplica a migration em um schema temporário com nome único, removido ao final. Não limpa nem modifica tarefas do schema da aplicação. O usuário de banco precisa poder criar schemas, como o usuário local do Compose. Nenhum teste usa SQLite como substituto de PostgreSQL.

No diretório `frontend`:

```sh
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm build
```

O lint é executado separadamente do build, conforme o [fluxo do Next.js](https://nextjs.org/docs/app/getting-started/installation). Para verificar o build local em execução, use `pnpm start`.

Para uma inspeção manual dos endpoints no PowerShell:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/health/database
```

O primeiro endpoint verifica apenas a API. O segundo executa `SELECT 1` no banco e devolve HTTP 503 com `{"detail":"Database unavailable"}` quando a conexão ou a consulta falha, sem retornar credenciais ou detalhes internos.

### Testes E2E com Playwright

A suíte usa Chromium contra os três serviços reais, incluindo as Server Actions e PostgreSQL. Execute em uma stack dedicada, que pode coexistir com o Compose de desenvolvimento. O override exige Docker Compose 2.24.4 ou superior (`!override`). Na raiz:

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml up --build --wait
```

O override usa somente valores fictícios, banco e volume próprios, frontend em `127.0.0.1:3300`, API em `127.0.0.1:8300` e PostgreSQL em `127.0.0.1:5433`. O arquivo de ambiente versionado é exclusivo para testes e evita depender do `.env` local. Dentro de `frontend`:

```sh
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
pnpm test:e2e
```

No Linux, use `pnpm exec playwright install --with-deps chromium` para instalar também as dependências de sistema do navegador. Não é necessário um container permanente para o Playwright.

Os testes usam roles, labels e expectativas com espera automática, sem sleeps arbitrários. Cobrem carga, criação, edição, limpeza de campos opcionais, filtros combinados, paginação, mudança de status, exclusão e erro de tarefa removida. Cada teste identifica seus próprios dados fictícios e remove somente os dados que criou. Execute uma suíte por vez nessa stack, começando com o banco vazio; a suíte verifica essa condição antes de cada teste. Se uma execução interrompida deixar resíduos, encerre a stack E2E com o comando abaixo e suba-a novamente antes de repetir os testes.

Em falhas, consulte `frontend/playwright-report/` e `frontend/test-results/`, incluindo screenshot e trace. Para abrir o relatório, execute `pnpm exec playwright show-report` em `frontend`.

Ao terminar, na raiz, remova apenas a stack de testes e seu volume descartável:

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml down --volumes
```

### Integração contínua

O workflow `.github/workflows/ci.yml` executa em Pull Requests e pushes para `main`, com jobs separados:

- **Backend:** Python 3.13, `uv sync --locked`, pytest sem banco, Ruff e formatação, migrations e testes de integração contra PostgreSQL 17 com pgvector real.
- **Frontend:** Node.js 24, `pnpm install --frozen-lockfile`, lint, typecheck e build de produção.
- **E2E:** a mesma stack Compose isolada, Chromium e suíte Playwright. Publica relatórios, traces e logs para diagnóstico; encerra a stack ao final.

Os jobs usam dependências dos lockfiles e valores de ambiente fictícios, sem secrets reais. A execução remota só ocorrerá após publicar a branch e abrir um Pull Request, ou enviar alterações para `main`; criar os arquivos localmente não dispara o GitHub Actions.

## Domínio e API de tarefas

| Campo | Tipo e comportamento |
| --- | --- |
| `id` | UUID gerado automaticamente |
| `title` | Obrigatório, de 1 a 200 caracteres após remover espaços das extremidades |
| `description` | Texto opcional, até 5.000 caracteres |
| `status` | `pendente` (padrão), `em_andamento`, `concluida` ou `cancelada` |
| `priority` | `baixa`, `media` (padrão), `alta` ou `urgente` |
| `due_at` | Prazo opcional; timestamp ISO 8601 com `Z` ou offset obrigatório |
| `created_at`, `updated_at` | Timestamps automáticos com timezone |

Os timestamps usam `TIMESTAMP WITH TIME ZONE` no PostgreSQL: preservam o instante, não o nome do fuso original. Exemplo de prazo: `2030-10-15T14:30:00-03:00`. Datas sem timezone são rejeitadas. Não há recorrência nem restrição artificial contra prazos passados.

| Endpoint | Resultado |
| --- | --- |
| `POST /tasks` | Cria tarefa; HTTP 201 |
| `GET /tasks` | Página por `created_at DESC, id DESC`; filtros opcionais `status` e `priority` combináveis |
| `GET /tasks/{task_id}` | Retorna uma tarefa; HTTP 200 ou 404 |
| `PATCH /tasks/{task_id}` | Atualização parcial; HTTP 200 ou 404 |
| `DELETE /tasks/{task_id}` | Exclusão definitiva; HTTP 204 sem corpo ou 404 |

No PATCH, campos omitidos são preservados; `description` e `due_at` aceitam `null` para limpeza. `title`, `status` e `priority` não aceitam `null`. Um objeto vazio (`{}`) não altera a tarefa nem `updated_at`; atualizações com campos editáveis atualizam o timestamp. Campos desconhecidos ou somente de leitura são rejeitados. Validações inválidas retornam 422; falhas de persistência retornam 503 com mensagem sanitizada. Não há autenticação nesta fase.

### Paginação e filtros

`GET /tasks` recebe `page` (padrão 1, de 1 a 2.147.483.647) e `page_size` (padrão 10, de 1 a 100). `status` e `priority` são opcionais e podem ser combinados com a paginação. Valores inválidos retornam 422.

```json
{"items": [], "total": 0, "page": 1, "page_size": 10}
```

`items` contém as tarefas da página e `total` conta todas as tarefas que atendem aos filtros, antes do recorte. Uma página além do total retorna `items: []`, preservando o número solicitado e o total. O número de páginas pode ser calculado por `ceil(total / page_size)`.

**Mudança de contrato da Fase 3:** a resposta deixou de ser uma lista simples e passou a ser este objeto. Consumidores devem ler `items` e os metadados. Os demais endpoints permanecem iguais; não há nova migration.

A consulta usa `LIMIT` e `OFFSET`, com desempate por UUID para manter a ordem determinística. É uma escolha simples para o volume atual. Inserções e exclusões concorrentes podem deslocar itens entre páginas; não há snapshot de navegação nem paginação por cursor.

Exemplo com dados fictícios no PowerShell:

```powershell
$body = @{
    title = "Preparar demonstracao do Athenas"
    description = "Revisar o fluxo com dados ficticios"
    priority = "alta"
    due_at = "2030-10-15T14:30:00-03:00"
} | ConvertTo-Json
$task = Invoke-RestMethod http://localhost:8000/tasks -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod "http://localhost:8000/tasks?status=pendente&priority=alta&page=1&page_size=10"
Invoke-RestMethod "http://localhost:8000/tasks/$($task.id)" -Method Patch -ContentType 'application/json' -Body '{"status":"concluida"}'
Invoke-RestMethod "http://localhost:8000/tasks/$($task.id)" -Method Delete
```

### Interface atual

A página carrega a lista no servidor Next.js. O formulário permite criar tarefas com descrição, prioridade e prazo. Cada tarefa permite editar título, descrição, prioridade, prazo e status, limpar campos opcionais, mudar status rapidamente ou confirmar exclusão. A edição envia somente os campos alterados pelo PATCH existente.

Status, prioridade, página e tamanho da página são representados por search params. Os filtros podem ser combinados ou removidos; trocar filtros reinicia a navegação na primeira página. Reload e voltar/avançar preservam a consulta. Os controles indicam a página atual e os limites da lista; páginas que deixam de existir após uma alteração são ajustadas para a última página disponível.

Há estados de carregamento, lista vazia, ausência de resultados filtrados, falha de carregamento e feedback de sucesso/erro nas ações. O prazo digitado é interpretado no fuso do navegador e enviado como ISO UTC; a exibição usa o horário local do navegador. Editar outros campos preserva o instante e a precisão do prazo existente. A interface requer JavaScript para suas ações interativas.

As mutações usam Server Actions, e `API_BASE_URL` permanece somente no servidor. O navegador não recebe nomes internos do Docker e não precisa de CORS. O indicador de saúde da API continua sendo liveness, separado da capacidade de carregar tarefas do banco.

## Migrations

Dentro de `backend`, com o banco em execução:

```sh
uv run alembic current
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "describe schema change"
uv run alembic check
```

O modelo `Task` herda de `app.db.base.Base` e é importado em `migrations/env.py` para descoberta pelo Alembic. Novos modelos devem seguir esse fluxo. Sempre revise uma migration gerada antes de aplicá-la. Não usamos `create_all()`.

A migration inicial cria apenas a extensão `vector`. O Alembic mantém sua tabela de controle `alembic_version`. O rollback remove a extensão sem `CASCADE`, de modo que objetos dependentes futuros impeçam a remoção acidental.

`0002_create_tasks` cria a tabela `tasks`, com UUID, limites de texto e constraints para título, status e prioridade. Seu downgrade remove somente essa tabela e seus dados; não altera a migration `0001_enable_vector` nem a extensão. A suíte valida esse downgrade exclusivamente em schemas temporários.

## Estrutura principal

```text
projeto-athenas/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # health.py e tasks.py
│   │   ├── core/config.py
│   │   ├── db/                # Base, engine e sessão por request
│   │   ├── models/task.py     # Persistência SQLAlchemy e enums
│   │   ├── schemas/task.py    # Contratos Pydantic
│   │   ├── services/tasks.py  # Operações de tarefas
│   │   └── main.py
│   ├── migrations/
│   ├── tests/
│   ├── alembic.ini
│   ├── pyproject.toml
│   ├── uv.lock
│   └── Dockerfile
├── frontend/
│   ├── src/app/              # Página, formulário, lista, estilos e Server Actions
│   ├── src/lib/              # Saúde, cliente HTTP e contratos de tarefas
│   ├── e2e/                  # Fixtures, cenários Playwright e ambiente fictício
│   ├── playwright.config.ts
│   ├── package.json
│   ├── pnpm-lock.yaml
│   └── Dockerfile
├── docs/architecture.md
├── compose.yaml
├── compose.e2e.yaml
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
├── AGENTS.md
└── README.md
```

As regras permanentes de contribuição estão em [AGENTS.md](AGENTS.md). Arquivos `.env`, ambientes virtuais, dependências, caches e dados locais não devem ser versionados. Os exemplos e testes usam exclusivamente dados fictícios.

## Próximos passos planejados

1. Revisar a Fase 3 e acompanhar a primeira execução remota da CI no próximo Pull Request.
2. Planejar autenticação e autorização antes de conectar dados pessoais ou corporativos.
3. Integrar gradualmente Google OAuth, Gmail, Calendar, Chat e OpenAI.

Integrações, RAG, embeddings e automações inteligentes pertencem a etapas futuras. Esta fase não inclui autenticação real, filas, Redis, microserviços ou Kubernetes.
