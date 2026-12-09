# Projeto Athenas

O Athenas reúne tarefas, compromissos e mensagens em um painel pessoal. Abra **Hoje** para decidir por onde começar, mova uma tarefa no Kanban e use o briefing ou o assistente para consultar as fontes que sustentam cada resposta.

**Duas contas, duas listas privadas de tarefas.** Ana cria uma tarefa. Ela aparece na lista de Ana e fica fora da lista e dos totais de Bruno. Mesmo com o identificador da tarefa, Bruno recebe `404` ao tentar consultá-la, editá-la ou excluí-la. [Ver o teste com duas contas](https://github.com/Lira-rev0/projeto-athenas/blob/62f5f39449e4f8e21e4a9086b5d7a0bc676143c2/backend/tests/test_auth_integration.py#L209-L241) · [Assistir ao vídeo da demonstração](docs/demo/mvp-jornada.webm)

## Experimentar a demo

Na raiz, com Docker Compose e as portas 3500, 8500 e 5535 livres, execute

```sh
docker compose --env-file demo.env -p athenas-integrated-demo -f compose.yaml -f compose.demo.yaml up --build --wait
```

Abra a página de entrada e selecione **Entrar na demonstração**. Cada visitante recebe tarefas e referências fictícias em uma sessão própria. As alterações persistem após recarregar. O assistente da demo calcula respostas por regras, sem chave de API ou conta Google. [Abrir a demo local](http://127.0.0.1:3500/login) · [Jornada de três minutos](docs/demo/README.md)

![Visão Hoje com tarefas, agenda e mensagens fictícias](docs/demo/mvp-hoje.png)

[Visão no celular](docs/demo/mvp-celular.png)

## Funcionalidades

Em 2 de dezembro de 2026, o responsável pelo projeto confirmou o login com uma conta Google real, a criação de uma tarefa fictícia, sua persistência após recarregar a página e o encerramento da sessão. A suíte automatizada e as capturas usam um provedor simulado e dados fictícios.

- API REST de tarefas com criação, filtros, paginação, detalhe, atualização e exclusão por proprietário.
- Resumo por status calculado no PostgreSQL para a conta autenticada. Cada contador abre a lista correspondente, inclusive quando há mais tarefas do que cabem na página.
- Alternância entre lista e Kanban. No quadro, arraste o cartão para outra coluna ou escolha o status em **Mover para**. Cada coluna tem paginação própria. A URL guarda o modo, os filtros e as páginas abertas.
- Login Google OpenID Connect com Authorization Code, PKCE e sessões revogáveis. O usuário local é identificado pelo `sub` validado.
- A interface identifica a conta, permite encerrar a sessão e mantém os fluxos de criação, edição, filtros e paginação.
- PostgreSQL em Docker, migrations versionadas e testes reais de persistência.
- Testes E2E com Playwright e CI com GitHub Actions para backend, frontend e navegação.
- Endpoints de saúde preservados: `GET /health` e `GET /health/database`.
- **Agenda e mensagens** exibem compromissos, remetentes e referências que o usuário pode associar ou remover de uma tarefa.
- **Calendar, Gmail e Google Chat** têm adaptadores de leitura com consentimento separado do login. No Chat, escolha até cinco conversas em Integrações. As mensagens selecionadas podem ser vinculadas a tarefas. A demo usa fontes fictícias. [Configuração e escopos](docs/google-oauth.md)
- **Briefing e assistente** identificam fontes e lacunas. O adaptador opcional da OpenAI opera no backend com contexto permitido, configuração explícita e autorização de uso.

O Compose publica portas em `127.0.0.1`. Uma implantação pública requer HTTPS, gestão de segredos e credenciais de banco com privilégios restritos. [Configuração OAuth](docs/google-oauth.md)

## Arquitetura e stack

```mermaid
flowchart LR
    Browser[Navegador] --> Frontend[Next.js / React]
    Frontend -->|Sessão e workspace| Backend[FastAPI]
    Backend -->|Troca do código e chaves públicas| Google[Google OpenID Connect]
    Backend -->|SQLAlchemy + Psycopg| Database[(PostgreSQL + pgvector)]
    Backend -.->|Consentimento separado| Workspace[Calendar, Gmail e Google Chat]
    Backend -.->|Opt-in| OpenAI[OpenAI]
    Alembic[Alembic] -->|Migrations| Database
```

| Camada | Tecnologias |
| --- | --- |
| Backend | Python 3.13, FastAPI, Pydantic Settings, SQLAlchemy 2.x, Psycopg 3, Alembic, PyJWT |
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

## Executar com login Google

Na raiz do repositório, copie o exemplo de configuração:

```powershell
# PowerShell
Copy-Item .env.example .env
```

```sh
# Linux/macOS
cp .env.example .env
```

Preserve um `.env` existente. Para habilitar a entrada, configure um cliente OAuth no Google Cloud e preencha as variáveis privadas do backend. Sem credenciais, a página informa que o login está indisponível. [Passo a passo do Google Cloud](docs/google-oauth.md)

```sh
docker compose config --quiet
docker compose up --build --wait
docker compose ps
```

O banco recebe um volume persistente. Depois que ele fica disponível, o backend executa `alembic upgrade head` antes de iniciar a API. O frontend aguarda a saúde do backend. O Compose usa builds de produção; alterações no código exigem rebuild.

| Endereço padrão | Resultado esperado |
| --- | --- |
| [localhost:3000](http://localhost:3000) | Redireciona para `/login` quando não autenticado |
| [localhost:8000/docs](http://localhost:8000/docs) | Documentação interativa da API |
| [localhost:8000/health](http://localhost:8000/health) | HTTP 200, `{"status":"ok"}` |
| [localhost:8000/health/database](http://localhost:8000/health/database) | HTTP 200, `{"status":"ok"}`, após consulta real ao banco |
| [localhost:8000/tasks](http://localhost:8000/tasks) | HTTP 401, `{"detail":"Authentication required"}` |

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
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --no-access-log
```

Em outro terminal, partindo da raiz:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

O backend lê o `.env` da raiz automaticamente. O frontend usa `http://127.0.0.1:8000` por padrão. Se a API estiver em outra porta, copie `frontend/.env.example` para `frontend/.env.local` e ajuste `API_BASE_URL`. Essa variável permanece no servidor e não é exposta ao navegador.

`BACKEND_PORT` e `FRONTEND_PORT` no `.env` configuram as portas publicadas pelo Compose. No modo local, ajuste `--port` no uvicorn e use `pnpm dev --port 3001` se precisar de outras portas. Ao mudar a porta do frontend, atualize `WEB_ORIGIN` e a URI de redirecionamento do Google para o mesmo endereço.

## Testes e verificações

No diretório `backend`:

```sh
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run alembic upgrade head --sql
```

Os testes sem banco verificam saúde, configuração, contratos de tarefas, recusa de requisições anônimas e ciclo da sessão, incluindo falha no commit antes do envio da resposta. Os testes de integração são opt-in e aparecem como `skipped` por padrão.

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

A integração testa o CRUD da Fase 3, a propriedade das tarefas entre dois usuários, filtros e totais por proprietário, constraints, preservação de registros legados e rollback real após falha no commit. Os testes de tarefas aplicam migrations em schemas temporários exclusivos, removidos ao final. O usuário de banco precisa poder criar schemas, como o usuário local do Compose.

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

A suíte usa Chromium contra o build de produção, FastAPI e PostgreSQL. A stack E2E fornece um provedor OIDC local que valida PKCE e emite ID tokens assinados com uma chave efêmera. O Compose E2E monta o simulador a partir de `backend/tests`. A imagem da API para uso normal exclui esse diretório.

Execute em uma stack dedicada, que pode coexistir com o Compose de desenvolvimento. O override exige Docker Compose 2.24.4 ou superior (`!override`). Na raiz:

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml up --build --wait
```

O override usa somente valores fictícios, banco e volume próprios, frontend em `127.0.0.1:3300`, API em `127.0.0.1:8300` e PostgreSQL em `127.0.0.1:5433`. O arquivo de ambiente versionado é exclusivo para testes e evita depender do `.env` local. Dentro de `frontend`:

```sh
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
pnpm test:e2e --project=chromium
```

Para testar ambas as jornadas, suba também a demo da seção inicial e execute `pnpm test:e2e` sem filtro. No Linux, `pnpm exec playwright install --with-deps chromium` instala o navegador e as dependências de sistema.

Se as portas padrão dos testes já estiverem ocupadas, use outro nome de projeto e ajuste as portas para o Compose e o Playwright no mesmo terminal. Por exemplo, esta sequência de PowerShell mantém o banco de testes em um volume próprio e deixa a demo em 3500.

```powershell
$env:FRONTEND_PORT = "3501"
$env:BACKEND_PORT = "8501"
$env:POSTGRES_PORT = "5536"
docker compose --env-file frontend/e2e/compose.env -p athenas-integrated-tests -f compose.yaml -f compose.e2e.yaml up --build --wait
cd frontend
pnpm test:e2e
```

Os cenários cobrem entrada, recusa de acesso anônimo, logout, expiração durante uma Server Action e os fluxos de CRUD da Fase 3. A fixture abre uma sessão pelo provedor simulado e remove somente as tarefas fictícias que criou no banco descartável.

Em falhas, consulte `frontend/playwright-report/` e `frontend/test-results/`, incluindo screenshot e trace. Para abrir o relatório, execute `pnpm exec playwright show-report` em `frontend`.

Ao terminar, na raiz, remova apenas a stack de testes e seu volume descartável:

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml down --volumes
```

### Integração contínua

O workflow `.github/workflows/ci.yml` executa em Pull Requests e pushes para `main`, com jobs separados:

- **Backend:** Python 3.13, `uv sync --locked`, pytest sem banco, Ruff e formatação, migrations, `alembic check` e testes de integração contra PostgreSQL 17 com pgvector real.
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
| `GET /tasks` | Página do proprietário por `created_at DESC, id DESC`, com filtros combináveis `status` e `priority` |
| `GET /tasks/{task_id}` | Retorna uma tarefa; HTTP 200 ou 404 |
| `PATCH /tasks/{task_id}` | Atualização parcial; HTTP 200 ou 404 |
| `DELETE /tasks/{task_id}` | Exclusão definitiva; HTTP 204 sem corpo ou 404 |

Todas as operações exigem uma sessão válida. A criação usa o UUID do usuário autenticado e `owner_id` fica fora dos contratos de escrita e leitura. Tarefas alheias, legadas sem proprietário ou inexistentes retornam a mesma resposta `404` em detalhe, edição e exclusão. Sessões ausentes, expiradas ou revogadas recebem `401`.

No PATCH, campos omitidos são preservados. `description` e `due_at` aceitam `null` para limpeza. `title`, `status` e `priority` exigem valores concretos. Um objeto vazio (`{}`) preserva a tarefa e `updated_at`. Atualizações com campos editáveis renovam o timestamp. Campos desconhecidos, campos somente de leitura e valores inválidos retornam `422`. Falhas de persistência retornam `503` com mensagem sanitizada.

### Paginação e filtros

`GET /tasks` recebe `page` (padrão 1, de 1 a 2.147.483.647) e `page_size` (padrão 10, de 1 a 100). `status` e `priority` são opcionais e podem ser combinados com a paginação. Valores inválidos retornam 422.

```json
{"items": [], "total": 0, "page": 1, "page_size": 10}
```

`items` contém as tarefas da página e `total` conta as tarefas do proprietário que atendem aos filtros, antes do recorte. Uma página além do total retorna `items: []`, preservando o número solicitado e o total. O número de páginas pode ser calculado por `ceil(total / page_size)`.

A consulta usa `LIMIT` e `OFFSET`, com desempate por UUID para manter a ordem determinística. É uma escolha simples para o volume atual. Inserções e exclusões concorrentes podem deslocar itens entre páginas; não há snapshot de navegação nem paginação por cursor.

### Interface atual

A página valida a sessão no servidor Next.js antes de carregar tarefas. O visitante é encaminhado para `/login`. Uma sessão vencida detectada pela página ou por uma Server Action leva à tela de entrada com uma mensagem de reautenticação.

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

Os modelos `Task` e `User` herdam de `app.db.base.Base` e são importados em `migrations/env.py` para descoberta pelo Alembic. Novos modelos devem seguir esse fluxo. Sempre revise uma migration gerada antes de aplicá-la.

A migration inicial cria apenas a extensão `vector`. O Alembic mantém sua tabela de controle `alembic_version`. O rollback remove a extensão sem `CASCADE`, de modo que objetos dependentes futuros impeçam a remoção acidental.

`0002_create_tasks` cria a tabela `tasks`, com UUID, limites de texto e constraints para título, status e prioridade. Seu downgrade remove somente essa tabela e seus dados; não altera a migration `0001_enable_vector` nem a extensão. A suíte valida esse downgrade exclusivamente em schemas temporários.

`0003_add_task_ownership` cria `users` e adiciona `tasks.owner_id`, uma chave estrangeira para o UUID do usuário. A migration preserva as tarefas antigas com proprietário nulo. A API as mantém inacessíveis até uma atribuição administrativa explícita, após verificação da titularidade. O downgrade remove usuários e vínculos e preserva as demais colunas das tarefas. Teste a reversão apenas em dados descartáveis. [Regras e transição legada](docs/architecture.md#dados-legados).

## Estrutura principal

```text
projeto-athenas/
├── backend/
│   ├── app/
│   │   ├── api/routes/        # health.py e tasks.py
│   │   ├── core/config.py
│   │   ├── db/                # Base, engine e sessão por request
│   │   ├── models/            # Usuários, tarefas e enums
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

1. Validar a leitura do Google Calendar, Gmail e Google Chat com contas de teste autorizadas. Usar os resultados para refinar as integrações. [Configuração e escopos](docs/google-oauth.md)
2. Validar o adaptador opcional da OpenAI com uma chamada real após aprovação do custo. [Roadmap](docs/roadmap.md)
3. Preparar a demonstração pública em HTTPS com dados fictícios, credenciais próprias e restauração de backup testada. [Preparação para publicação](docs/demo/README.md#publicação)
