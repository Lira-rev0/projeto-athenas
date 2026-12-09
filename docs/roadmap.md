# Roadmap — Projeto Athenas

O MVP reúne a jornada de entrada, tarefas/Kanban, agenda, mensagens, briefing, assistente e gerenciamento das fontes. A demo permite experimentar essa jornada com dados fictícios. [Roteiro local](demo/README.md) · [Estratégia de portfólio](portfolio-strategy.md)

O roadmap não é imutável. As fases podem ser ajustadas conforme o produto evolui, desde que mudanças relevantes sejam documentadas.

Legenda:

- ✅ concluída
- 🚧 em andamento
- ⏳ planejada

## Fase 1 — Fundação técnica ✅

Objetivo: criar uma base profissional e reproduzível para o desenvolvimento.

Entregue:

- monorepo;
- FastAPI;
- Next.js;
- TypeScript;
- PostgreSQL 17;
- pgvector;
- SQLAlchemy;
- Alembic;
- Docker Compose;
- endpoints de saúde;
- testes;
- lint e type checking;
- documentação inicial de arquitetura.

Resultado:

Frontend, backend e banco executando de forma integrada e reproduzível.

---

## Fase 2 — Primeiro vertical slice: tarefas ✅

Objetivo: implementar o primeiro domínio real de ponta a ponta.

Entregue:

- entidade Task;
- UUID;
- título;
- descrição;
- status;
- prioridade;
- prazo;
- timestamps;
- migration versionada;
- CRUD REST;
- filtros de API;
- validação com Pydantic;
- serviço de tarefas;
- tratamento de transações;
- testes de unidade;
- testes de integração com PostgreSQL real;
- interface de tarefas;
- criação;
- mudança de status;
- exclusão;
- feedback de erro e sucesso.

Resultado:

Primeiro fluxo funcional completo:

Frontend → API → regras → persistência → PostgreSQL.

---

## Fase 3 — Maturidade do fluxo de tarefas e qualidade ✅

Objetivo: transformar o primeiro vertical slice em um fluxo mais completo e automatizar sua validação.

O fluxo de tarefas e o workflow de CI chegaram à `main` com o MVP integrado. [Pull request #4](https://github.com/Lira-rev0/projeto-athenas/pull/4)

### Produto

- edição de título, descrição, prioridade, prazo e status pela interface;
- limpeza dos campos opcionais pelo PATCH parcial existente;
- filtros combináveis por status e prioridade na interface;
- paginação por página/tamanho, total filtrado e ordenação estável;
- filtros e paginação na URL, com navegação voltar/avançar;
- ajuste de página após exclusões ou mudanças que removam itens dos filtros.

### Testes

- testes PostgreSQL reais de paginação, totais, filtros, limites e edição;
- suíte Playwright em Chromium contra a stack real isolada;
- cobertura de carga, criação, edição, limpeza de campos opcionais, filtros, paginação, mudança de status, exclusão e falha de tarefa removida;
- diagnósticos em falhas, sem sleeps arbitrários nem endpoints de limpeza de produção.

### CI

Workflow GitHub Actions em Pull Requests e pushes para `main`, com jobs separados:

Backend:

- pytest;
- Ruff;
- verificação de formatação;
- migrations e integração com PostgreSQL 17/pgvector real.

Frontend:

- ESLint;
- TypeScript;
- build.

E2E:

- build e saúde dos três serviços no Compose isolado;
- suíte Playwright;
- relatórios e logs para diagnóstico;
- limpeza da stack de testes.

Resultado:

Na revisão `62f5f39` da `main`, passaram os três jobs do GitHub Actions. O backend foi testado com PostgreSQL, o frontend passou por lint, verificação de tipos e build, e os testes de ponta a ponta rodaram em Chromium com Docker Compose. [Execução da CI](https://github.com/Lira-rev0/projeto-athenas/actions/runs/47523338429)

---

## Fase 4 — Identidade e autorização ✅

Objetivo: preparar o sistema para dados pertencentes a usuários reais.

### Fase 4A — Fundação implementada

- Usuário local com UUID e suporte ao `sub` estável do Google.
- Propriedade obrigatória para novas gravações de tarefas, com preservação das tarefas legadas em isolamento.
- Autorização por proprietário no CRUD, nos filtros e nos totais paginados.
- Requisições anônimas recusadas por padrão e isolamento de dois usuários testado em PostgreSQL real.

### Fase 4B — Login e sessão

- Google OpenID Connect com Authorization Code, PKCE, validação do ID token e vínculo por `sub`.
- Sessões persistidas e revogáveis, proteção das rotas e Server Actions, login e logout na interface.
- Testes em PostgreSQL e Chromium com provedor simulado, incluindo o fluxo de tarefas da Fase 3.
- Em 02/12/2026, o responsável confirmou login real, criação de uma tarefa fictícia, recarga e logout. Na `main`, a CI validou o isolamento entre duas contas e a revogação da sessão no logout. [Configuração OAuth](google-oauth.md) · [Execução da CI](https://github.com/Lira-rev0/projeto-athenas/actions/runs/47523338429)

Nenhuma integração com e-mails ou calendários reais deve ocorrer antes desta fase.

---

## Fase 5 — Google Calendar 🚧

O adaptador consulta a agenda principal mediante consentimento de leitura separado. A demo e os testes cobrem eventos normalizados. Falta validar o provedor com uma conta de teste.

Planejado:

- conexão autorizada com Google Calendar;
- leitura de calendários;
- leitura de eventos;
- persistência ou sincronização somente quando necessário;
- tratamento de renovação/revogação de autorização;
- representação de compromissos no Athenas.

Resultado esperado:

O usuário consegue consultar tarefas e compromissos no mesmo produto.

---

## Fase 6 — Gmail 🚧

O adaptador lê metadados de mensagens marcadas com estrela. O usuário cria e remove vínculos com tarefas. O consentimento ao vivo e os requisitos do Google para distribuição são os próximos marcos.

Planejado:

- acesso autorizado ao Gmail;
- leitura controlada de mensagens;
- identificação de mensagens relevantes;
- associação entre mensagens e demandas quando houver regra clara;
- tratamento seguro de conteúdo externo.

Evitar transformar automaticamente todo e-mail em tarefa.

---

## Fase 7 — Assistente de IA 🚧

Briefing e assistente por regras utilizam dados e referências da sessão. O adaptador OpenAI ordena um conjunto limitado de tarefas autorizadas e valida os índices devolvidos. Falta validar uma chamada real com aprovação de custo.

Planejado:

- integração com OpenAI;
- chat do Athenas;
- ferramentas para consultar tarefas;
- ferramentas para consultar calendário;
- ferramentas para consultar contexto permitido;
- respostas fundamentadas nos dados disponíveis;
- ações somente mediante autorização adequada.

RAG, embeddings e pgvector devem ser adicionados somente se houver caso de uso que justifique recuperação semântica.

---

## Fase 8 — Google Chat e novas fontes 🚧

O conector de Chat oferece consentimento de leitura, listagem paginada e seleção de até cinco conversas por usuário. Mensagens recentes das conversas escolhidas participam dos vínculos e do briefing. A validação com provedores simulados cobre isolamento, limite e remoção de seleção. A compatibilidade de cada conta depende da autorização e da disponibilidade da Chat API.

Planejado:

- avaliar capacidades e restrições da API do Google Chat;
- integrar somente os dados e operações tecnicamente viáveis;
- manter conectores desacoplados da lógica principal do domínio.

Outras integrações poderão ser avaliadas posteriormente.

---

## Fase 9 — Publicação e maturidade operacional ⏳

A primeira demonstração local já inclui o painel responsivo, capturas para computador e celular, vídeo e roteiro reproduzível com dados fictícios. A publicação em HTTPS continua planejada. [Demonstração](demo/README.md)

Objetivo: transformar o projeto local em uma aplicação demonstrável publicamente.

Planejado:

- ambiente de deploy;
- banco gerenciado;
- HTTPS;
- gestão de secrets;
- migrations no deploy;
- logging estruturado;
- observabilidade básica;
- monitoramento de erros;
- estratégia de backup;
- documentação de operação.

Revisar também:

- segurança;
- dependências;
- performance;
- acessibilidade;
- experiência mobile.

---

## Princípios do roadmap

O Athenas não deve avançar de fase apenas para aumentar a quantidade de funcionalidades.

Antes de cada nova fase:

1. confirmar que a fase anterior está estável;
2. revisar o problema que a próxima fase resolve;
3. manter o menor escopo capaz de demonstrar o conceito;
4. implementar testes relevantes;
5. atualizar documentação;
6. concluir através de Pull Request.

Decisões arquiteturais importantes podem gerar ADRs em `docs/decisions/`.
