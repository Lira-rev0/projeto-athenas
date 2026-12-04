# Athenas — Guia mestre de produto, engenharia e portfólio

> **Revisão 2.0 | 03/12/2026 | Estratégia: entrega integrada primeiro, maturidade progressiva depois**
>
> Baseline: [`feat/kanban` @ `70a9ac6`](https://github.com/Lira-rev0/projeto-athenas/tree/70a9ac6a278581f1f2a937d68bb07ea604327376). Destino sugerido: `docs/portfolio-strategy.md`. Este documento substitui a estratégia de execução da revisão 1.0; não substitui automaticamente os fatos registrados no código ou os demais documentos do repositório. Projeto pessoal, exclusivamente com dados próprios autorizados ou fictícios.

## 1. Direção executiva

**Entregar um produto integrado, experimentável e tecnicamente defensável antes de aprofundar cada módulo.**

O Athenas é um workspace pessoal de produtividade para profissionais que precisam acompanhar tarefas, compromissos, mensagens e prioridades sem alternar continuamente entre ferramentas. Sua proposta é reunir contexto autorizado e transformá-lo em uma visão diária acionável, com assistência de IA quando útil.

O objetivo profissional é demonstrar competência para vagas de desenvolvimento backend (Python, APIs e engenharia de software), com uma interface que permita ao recrutador experimentar a solução. O projeto não deve ser um CRUD decorado com IA, nem uma coleção de frameworks escolhidos para preencher currículo.

A fundação técnica existente permite mudar a estratégia: em vez de aguardar a maturidade completa de Calendar, depois Gmail, depois IA, desenvolveremos o **MVP integrado — versão candidata v0.1**. A nomenclatura v0.1 é proposta, não uma tag existente. O primeiro ciclo termina com o produto funcionando de ponta a ponta em ambiente local, com demo identificada, testes críticos e evidências. Os ciclos posteriores corrigirão problemas reais de uso e prepararão publicação segura.

### 1.1 O que muda e o que permanece

| Antes | Agora |
| --- | --- |
| Aprovação humana a cada pequena funcionalidade | Uma missão ampla, com checkpoints internos e revisão ao fim |
| Amadurecer um módulo antes de iniciar outro | Completar primeiro a jornada mínima transversal |
| Muitos prompts e esperas entre fases | Um prompt executor, com autonomia delimitada |
| Otimizar cada parte antecipadamente | Medir e refinar após experimentar o todo |
| Testes e documentação por pacote pequeno | Testes críticos durante a construção e suíte integrada ao final |

**Não muda:** arquitetura simples, isolamento de usuários, autorização explícita, proteção de segredos, integridade dos dados, testes de segurança, Git seguro, honestidade sobre evidências e controle de publicação. Segurança e perda de dados não são rebarbas adiáveis.

## 2. Baseline verificada e fontes de verdade

| Item | Situação em 03/12/2026 |
| --- | --- |
| Repositório | [projeto-athenas](https://github.com/Lira-rev0/projeto-athenas) |
| Branch principal | [`main` @ `c8a2151`](https://github.com/Lira-rev0/projeto-athenas/commit/c8a215148a78bc2081ca871efa2f5744e6ceb832) |
| Branch de referência | [`feat/kanban` @ `70a9ac6`](https://github.com/Lira-rev0/projeto-athenas/commit/70a9ac6a278581f1f2a937d68bb07ea604327376), 21:22 BRT |
| Comparação | 9 commits à frente, 0 atrás; 69 arquivos retornados na comparação do GitHub |
| PR e CI | Não foi encontrado PR aberto; na consulta anterior não havia runs de push/PR no SHA. Merge e CI remota seguem pendentes segundo o Codex. |
| Kanban | Alternância lista/quadro, arraste ou seletor Mover para, filtros, paginação independente por coluna e persistência de status |
| Validação relatada pelo Codex | 12 testes aprovados, além de lint, TypeScript e build. Tipo e abrangência dos 12 testes não foram especificados no relato; não confundir com a suíte completa. |
| Ambiente relatado | `http://localhost:3400/?view=kanban`; confirmar disponibilidade local antes de usar |
| Materiais | Capturas e vídeo anteriores; Codex informou que não produziu vídeo novo para Kanban |

A leitura de código e documentação da branch mostrou CRUD, filtros, paginação, totais por status, autenticação Google OIDC, autorização por proprietário, sessões persistidas e revogáveis, testes PostgreSQL, E2E Playwright e workflow de CI. O README registra teste manual de login real em 02/12/2026. Calendar, Gmail, Chat, OpenAI e recuperação semântica permanecem planejados, não comprovados como capacidades em execução. A extensão pgvector está habilitada, o que não equivale a RAG implementado.

A análise não executou testes, não acessou o computador local, não verificou todos os arquivos ou histórico de segredos e não alterou o repositório. Os resultados do Codex são evidências relatadas, não validação independente. No início da próxima missão, conferir os SHAs atuais, mudanças locais, PRs e divergências. Se a base mudou, preservar os avanços e ajustar o plano sem sobrescrever trabalho.

### 2.1 Documentação sem duplicidade

| Fonte | Responsabilidade |
| --- | --- |
| `AGENTS.md` | Instruções permanentes aos agentes |
| `README.md` | Apresentação, status real, execução e demo |
| `docs/product.md` | Problema, usuário, proposta e limites |
| `docs/architecture.md` | Arquitetura que realmente existe e seus trade-offs |
| `docs/roadmap.md` | Ciclos e status de execução, com evidências |
| `docs/portfolio-strategy.md` | Este guia: estratégia, escopo, critérios de entrega e portfólio |
| `docs/demo/README.md` e `docs/google-oauth.md` | Reprodução da demo e configuração OAuth |
| `docs/decisions/` | ADRs somente quando uma decisão relevante justificar registro próprio |

O código e os testes são referência de comportamento atual; documentos aprovados orientam a direção. Atualizar apenas os arquivos afetados. Não criar uma coleção de relatórios ou planos equivalentes.

## 3. O produto que queremos experimentar

### 3.1 Jornada principal

1. Entrar com Google em ambiente pessoal autorizado ou iniciar uma sessão de demonstração fictícia sem conta Google.
2. Visualizar em uma tela tarefas prioritárias, atrasadas e próximas, agenda e mensagens relevantes.
3. Criar uma tarefa, alterar prioridade/prazo e mover a tarefa no Kanban; recarregar e verificar persistência.
4. Consultar compromissos de hoje e dos próximos dias, entendendo a origem e o horário.
5. Escolher uma mensagem de exemplo ou autorizada e associá-la a uma tarefa, com referência à origem.
6. Perguntar ao assistente: “O que devo priorizar hoje?” e receber um resumo com referências verificáveis, ou um briefing determinístico identificado quando IA estiver indisponível.
7. Continuar usando tarefas quando um provedor externo estiver desconectado, com falha ou sem configuração.
8. Encerrar a sessão, limpar dados da demo quando aplicável e garantir que outra sessão não veja os dados anteriores.

### 3.2 Navegação e experiência

- **Visão geral / Hoje:** prioridades, prazos, próximos eventos, mensagens e briefing; links para os módulos. A tela deve ajudar a decidir o próximo passo, não ser apenas uma coleção de contadores.
- **Tarefas:** preservar lista e Kanban atuais, CRUD, filtros, paginação e totais. Não duplicar o domínio.
- **Agenda:** visão simples em lista por data; não construir um calendário completo nesta rodada.
- **Mensagens:** lista seletiva e associação a tarefa. Diferenciar Gmail de Chat e mostrar origem; nenhum envio.
- **Assistente:** chat enxuto ou formulário de perguntas com respostas referenciadas; atalhos para perguntas úteis.
- **Configurações / Integrações:** status, origem dos dados, conectar/desconectar, permissões, falhas, limites e modo demo.

Manter navegação consistente em desktop e celular, labels acessíveis, foco visível, alternativa ao arraste, estados vazios, loading, erro recuperável e ações realmente funcionais. Visual de personalidade própria, cores vivas com contraste adequado, referências gregas/pixel art discretas; não atrasar a entrega por animações ou redesign completo. Evitar dashboards genéricos com métricas irrelevantes.

## 4. Escopo da missão integrada v0.1

**P0** é necessário para a jornada local integrada. **P1** é alvo de implementação no mesmo ciclo quando viável e seguro; bloqueios externos não impedem a entrega P0. **P2** fica para depois da experimentação, salvo necessidade crítica comprovada.

| Módulo | P0: entrega mínima integrada | P1: implementação real ou evidência adicional | P2: refinamento posterior |
| --- | --- | --- | --- |
| Base | Preservar e verificar tarefas, identidade, sessão e Kanban | Correções necessárias, regressão e CI preparada | Refatoração ampla apenas se necessária |
| Dashboard | Hoje/prioridades/agenda/mensagens/briefing com navegação | Ajustes de fluxo após uso | Personalização, widgets |
| Calendar | Eventos normalizados, interface e fixture funcional | Adaptador real, autorização separada, leitura e desconexão | Escrita, sync em background, múltiplos calendários complexos |
| Gmail | Mensagens seletivas fictícias, vínculo persistente a tarefa | Adaptador real de leitura mínima onde autorizado, sem ingestão massiva | Busca avançada, classificação e automação |
| Google Chat | Representar contexto fictício de mensagens com origem; avaliação objetiva da API | Leitura real somente se escopo e permissões viáveis | Integrações abrangentes e escrita |
| IA | Briefing por regras, ferramentas tipadas e fluxo com referências verificáveis | Adaptador OpenAI real de leitura, opt-in e orçamento, se configurado | Ações autônomas, memória e recuperação semântica |
| Demo | Sessão individual, dados fictícios, fluxo ponta a ponta, sem credencial externa | Pacote de capturas/vídeo, smoke real autorizado | Demo pública com limites e operação aprovada |
| Infra | Compose reproduzível, health, migrations, logs seguros, CI executável | Preparação de deploy e runbook mínimos | Escala, filas e observabilidade avançada |

**Estratégia para bloqueios:** implementar os contratos e adaptadores mínimos das integrações Calendar, Gmail e OpenAI sempre que tecnicamente possível, usando testes de provedor e configuração desabilitada por padrão. Uma credencial ausente não é motivo para desistir do restante da jornada. Não chamar um adaptador de validado em produção sem smoke real; quando escopo/política impedir o acesso, manter a capacidade identificada como demo ou indisponível. Google Chat real e uso de pgvector são condicionais por design. Não inventar botões que dizem funcionar mas não executam operação alguma.

## 5. Arquitetura e tecnologias — preservar, não reconstruir

```mermaid
flowchart LR
    U[Navegador] --> F[Next.js BFF]
    F --> B[FastAPI - monolito modular]
    B --> D[(PostgreSQL)]
    B --> I[Identidade e sessoes]
    B --> T[Tarefas e Kanban]
    B --> C[Integracoes autorizadas]
    B --> A[Briefing e assistente]
    I --> G[Google OIDC]
    C -. consentimento .-> E[Calendar / Gmail / Chat]
    A -. opt-in .-> O[OpenAI]
    A --> T
    A --> C
```

Diagrama-alvo: setas de integrações e assistente indicam capacidades desta missão ou condicionais, não prova de implementação prévia. O banco atende os módulos pelo backend; nenhuma chave externa vai para o navegador.

| Tecnologia | Justificativa para o produto e recrutador |
| --- | --- |
| Python 3.13, FastAPI, Pydantic | API REST tipada, validação, contratos e serviços; domínio backend central |
| SQLAlchemy 2, Psycopg, PostgreSQL 17 | Integridade, transações, ownership, consultas e índices reais |
| Alembic | Evolução controlada do schema; preservar dados e migrations existentes |
| Next.js/React/TypeScript | UI utilizável e BFF de mesma origem; centralizar credenciais e chamadas no servidor |
| Google OIDC/OAuth | Identidade real, autorização granular e integração externa justificável |
| OpenAI | Resposta contextual com ferramentas de leitura e limites; não substitui regras determinísticas |
| pgvector | Extensão já disponível; não obrigar embeddings sem benefício medido |
| Docker/Compose, uv, pnpm e lockfiles | Setup reproduzível, dependências fixadas e ambientes isolados |
| pytest, Ruff, ESLint, TypeScript, Playwright | Testar comportamento, banco real, qualidade estática e jornada do usuário |
| GitHub Actions | CI backend/frontend/E2E; CD/deploy não é uma capacidade já comprovada |

Manter monorepo com backend e frontend independentes e monólito modular no FastAPI. Rotas HTTP, schemas, serviços, modelos/persistência e adaptadores externos têm responsabilidades claras. Não criar microserviços, Kubernetes, event sourcing, Redis, filas, RLS obrigatória, framework de agentes ou uma camada genérica de repositórios apenas por aparência. Não trocar versões/dependências sem motivo, nem iniciar async rewrite do SQLAlchemy síncrono. Evitar duplicar regras no BFF e no frontend.

Preservar as garantias da base: `owner_id` determinado pelo usuário autenticado; 404 uniforme para tarefas alheias/inexistentes/legadas; 401 para sessão inválida; 422 para entradas inválidas; PATCH parcial com campos omitidos preservados e `null` apenas para opcionais; timestamps com timezone; confirmação transacional antes do sucesso; bloqueio de linha nas mutações existentes; ordem determinística e paginação atual. O Kanban muda status das mesmas tarefas, não cria registros paralelos nem promete ordenação manual persistida dentro da coluna.

## 6. Contratos técnicos mínimos por capacidade

Os nomes abaixo representam interfaces sugeridas. Inspecionar o código para escolher caminhos e nomes compatíveis; não inventar endpoints existentes. Reutilizar os serviços atuais.

### 6.1 Dashboard e contexto diário

- Agregar tarefas de forma autorizada, reutilizando `/tasks`, `/tasks/summary` e serviços de consulta. Se necessário, criar endpoint de briefing/visão diária com projeção mínima; não calcular totais a partir apenas da primeira página.
- Regras explícitas: identificar atrasadas, próximas e prioridades, não tratar concluídas/canceladas como pendências. Definir janela e timezone; mostrar origem, atualização e seções indisponíveis.
- Consultas externas independentes e limitadas: falha de uma fonte não derruba toda a interface. Evitar chamadas duplicadas, limitar resultados e medir latência antes de adicionar cache.
- Testar ordenação, datas, ausência de itens e falha parcial. Uma experiência com dados sintéticos deve usar as mesmas regras de domínio e contratos da real.

### 6.2 Consentimento e credenciais de integrações

Login Google atual usa identidade (`openid`, `email`, `profile`) e descarta tokens do provedor; **isso não autoriza ler Calendar, Gmail ou Chat**. Implementar autorização de leitura separada, explícita e incremental. Verificar na documentação oficial vigente os escopos mínimos, classificação, verificação e políticas de dados antes de ativar cada fonte.

- Sessão do Athenas vinculada à tentativa OAuth, `state` de uso único, PKCE, expiração, callback específico, comparação de identidade autorizada com o usuário local e proteção de origem/CSRF. Recusar associação acidental de outra conta.
- Se persistir tokens recuperáveis, usar criptografia autenticada com chave externa ao banco e código, nunca apenas hash; armazenamento por owner e provedor/escopo. Não substituir refresh token válido por valor ausente. Tratar rotação, revogação, escopo insuficiente, expiração e desconexão; revogar no provedor quando aplicável e informar o resultado.
- Nunca logar tokens, cookies, queries OAuth ou payloads privados. Proibir credenciais corporativas. Configurar exemplos fictícios; não sobrescrever `.env` existente.
- Clientes com timeout, limites de paginação, erros sanitizados, retry limitado com backoff/jitter apenas para operações transitórias seguras, respeitar `Retry-After` quando aplicável. Não repetir indefinidamente 401/403. Não permitir URLs arbitrárias vindas do cliente ou do modelo.
- Preferir leitura sob demanda; sem sincronização em massa. Se um vínculo precisar persistir, usar identificador externo, owner, origem e constraint de unicidade quando pertinente. Migrations pequenas e revisáveis, sem perda de dados.

### 6.3 Calendar

Recorte: próximo evento, hoje e próximos 7 dias como janela inicial; título, início/fim, origem e link permitido. Normalizar datas com timezone, eventos de dia inteiro sem convertê-los em instantes arbitrários, recorrência retornada pela API, eventos cancelados e paginação. Manter estados desconectado, autorizado, sem eventos e erro. Sem escrita, sem importar calendários inteiros, sem jobs periódicos. Usar fixtures de contrato e smoke real somente com conta pessoal autorizada. Se não houver credenciais, entregar adaptador testado, instruções e demo; marcar live não validado.

### 6.4 Gmail e Chat

Gmail: consulta de recorte explícito e limitada; metadados mínimos, por exemplo assunto, remetente, data e referência, conforme escopo permitido. Selecionar mensagem e associar à tarefa por decisão humana. Vínculo restrito ao proprietário, idempotente, persistente, com indicação de origem e possibilidade de remoção. Não ingerir caixa inteira, anexos, HTML ativo ou corpos completos por padrão; não enviar, apagar, marcar lido nem criar tarefas automaticamente. Não presumir que um escopo de metadados permite qualquer filtro ou leitura de corpo. Se escopos/verificação/política impedirem a consulta, usar fixture identificada e documentar o bloqueio.

Google Chat: demonstrar a experiência de uma mensagem com origem Chat e avaliar API, tipo de autorização e recursos efetivamente acessíveis. Não presumir leitura de conversas pessoais indiscriminadas. Implementar adaptador real somente se houver acesso legítimo, recorte e segurança verificáveis; sem essa condição, apresentar demo e pendência explícita, sem falsa promessa.

Dados externos são conteúdo não confiável. Não executar HTML, instruções, links ou anexos recebidos. Expor somente conteúdo autorizado e necessário. Desconexão impede novas leituras; definir retenção/remoção de referências locais. Não apresentar dados sintéticos como mensagens reais.

### 6.5 Assistente contextual e IA

Primeiro, um briefing determinístico com prioridades, prazos e agenda (baseline, fallback e recurso útil por si só). Em seguida, um assistente de leitura com uma pequena interface de ferramentas tipadas, por exemplo `list_my_tasks`, `get_my_task`, `list_upcoming_events` e `get_linked_message_context` quando permitido. O backend injeta a identidade; nenhuma ferramenta recebe owner fornecido pelo modelo, SQL ou URL arbitrária. Validar argumentos, limites, referências e conteúdo retornado.

Implementar integração OpenAI no backend com SDK/API oficiais suportados na data da execução. Verificar documentação e modelo disponíveis em vez de fixar nomes/preços por suposição. Usar respostas estruturadas ou validação equivalente; cada referência exibida deve existir nos resultados autorizados. Declarar lacunas em vez de inventar tarefas, eventos ou mensagens. O modelo não pode alterar estado, enviar e-mail, executar comandos nem seguir instruções encontradas em dados externos. Nunca confiar no prompt como único controle de autorização.

- Consentimento separado para enviar contexto ao provedor de IA, com minimização, informação de privacidade e respeito às políticas dos provedores de origem. Não enviar conteúdo Google ao modelo sem verificar permissões e requisitos de tratamento; começar com dados próprios/sintéticos e tarefas permitidas.
- Chave somente no servidor; opt-in real, teto financeiro aprovado, limites configuráveis de tamanho de contexto, saída, tool calls, concorrência e timeout total. Proposta inicial conservadora: até 3 rodadas de ferramentas, até 10 itens por fonte e timeout total de 30 s, ajustáveis após avaliação; não são SLAs medidos. Sem chamadas pagas automáticas nesta missão sem autorização específica.
- Registrar modelo, duração, uso informado e custo estimado quando preço verificado, sem registrar texto privado. Rate limit e fallback quando orçamento, provedor ou credencial não permitem a chamada; nenhum retry ilimitado.
- Demo usa briefing determinístico/fixture explicitamente rotulado, sem chave nem chamada paga; a UI permite experimentar perguntas suportadas com resultado real calculado sobre dados sintéticos. Não rotular uma resposta de regra/fixture como resposta gerada por modelo. Testes da integração usam provedor simulado e contrato; smoke OpenAI real é opcional mediante consentimento e orçamento autorizados.
- Avaliação inicial: pequeno conjunto sintético de casos de prioridades, datas, dados vazios, contexto conflitante, referência inválida, isolamento, prompt injection indireto, indisponibilidade e tentativa de ação não autorizada. Ampliar após feedback. Comparar a utilidade com o briefing sem IA antes de adicionar complexidade.

### 6.6 pgvector e evoluções fora da missão

A extensão permanece habilitada. Não criar pipeline de embeddings por obrigação. Após a jornada completa, se consultas por contexto/decisões não forem bem respondidas por filtros e busca textual, comparar recuperação semântica com baseline usando gabarito sintético (recall@k, latência, custo). Somente depois implementar vetores com ownership, origem, versão e exclusão sincronizada. Sem coleta massiva de mensagens. Ações de escrita via IA, webhooks, jobs duráveis, colaboração multiusuário avançada e integrações adicionais ficam fora da v0.1. Para ações futuras, confirmação real no servidor, idempotência, autorização e auditoria são requisitos.

## 7. Demonstração: parte do produto, não enfeite

A demo deve permitir que um recrutador percorra a jornada sem disponibilizar sua conta Google ou chave de API. Construir um modo **explicitamente separado**, desabilitado por padrão no ambiente real, usando banco/volume/ambiente de demonstração isolados dos dados pessoais e das credenciais externas.

- Criar sessão de visitante pelo backend em ambiente demo, com owner exclusivo por sessão/visitante, expiração e dados sintéticos semeados de forma idempotente. Usar autorização existente por proprietário; não criar login mestre, usuário compartilhado ou bypass de autenticação. Logout/reinício devem ter comportamento documentado. Isolar duas sessões e limpar apenas dados sintéticos expirados com mecanismo seguro; não apagar dados de outros usuários.
- Ativar somente com configuração explícita e guardas verificáveis. Nenhuma rota de demo ou mock de OIDC do E2E pode habilitar acesso ao ambiente real. Não transportar credenciais reais para a demo. Manter testes de modo desabilitado e de isolamento.
- Seed com uma jornada coerente: tarefas em status variados, ao menos um prazo crítico, eventos próximos em datas relativas e mensagens fictícias relacionadas a uma demanda. Identificar fonte demo em UI e contratos; separar dados reais, fictícios e fonte indisponível.
- A demo não chama Google ou OpenAI. O briefing pode ser calculado com dados sintéticos; o adaptador de IA pode ser testado por fixture claramente identificada. Nenhuma cobrança externa automática. Evitar uma cópia visual sem interação real.
- Para publicação posterior, avaliar limite por origem/sessão, expiração/limpeza, abuso, volume de dados, cookies HTTPS, isolamento de rede, budget e proteção de segredos. Não expor endpoints de teste. Se não for possível garantir isso na missão, manter demo local e vídeo como evidência; não tornar pública.

Aceite de uso: em uma sessão limpa, uma pessoa sem contexto prévio consegue iniciar a demo, criar uma tarefa, movê-la, abrir agenda, relacionar mensagem e receber briefing com referências em poucos minutos, sem configuração Google. Segunda sessão não vê a primeira. Capturar tela desktop/mobile e vídeo curto apenas com dados fictícios, se o ambiente permitir; se a captura não ocorrer, registrar a pendência sem inventar evidência.

## 8. Plano de execução: cinco ciclos, uma missão imediata

| Ciclo | Resultado | Critério de transição |
| --- | --- | --- |
| 1 — Baseline | Estado local preservado, branch correta e regressões críticas conhecidas | Base segura e executável ou bloqueios isolados |
| 2 — Construção integrada (missão atual) | Dashboard, módulos, demo, conectores, briefing/IA, jornada ponta a ponta | Fluxo P0 utilizável; P1 entregue/testado ou bloqueio justificado |
| 3 — Uso real e feedback | Explorar o produto inteiro, registrar falhas e fricção do usuário | Lista curta de problemas reproduzíveis e priorizados |
| 4 — Maturidade | Corrigir P0/P1, melhorar segurança, acessibilidade, desempenho e confiabilidade conforme evidências | Testes críticos/CI e critérios de release satisfeitos |
| 5 — Portfólio público | Release candidata, demo segura, README/case, documentação e aprovação de publicação | Avaliador consegue usar e entender; ambiente e custos aprovados |

**Os ciclos 1 e 2 são uma única missão do Codex agora.** As fases internas não exigem uma resposta humana entre elas. Fazer inspeção breve e implementar, não encerrar só com auditoria/plano. Preparar os artefatos de apresentação e deploy no mesmo ciclo quando possível, sem publicar. Se uma integração real bloquear, seguir com as demais e com a demo. Não aumentar o escopo para preencher tempo.

### 8.1 Checkpoints internos da missão

| Checkpoint | Entrega operacional | Gate interno |
| --- | --- | --- |
| A | Inventário Git, proteção do trabalho local, execução da base | Sem sobrescrever alterações e sem regressão crítica ignorada |
| B | Contratos de fontes e demo, migrações necessárias | Ownership, sessão, isolamento, dados sintéticos |
| C | Dashboard, agenda, mensagens, vínculo e integrações | Jornada funcional e erros por fonte |
| D | Briefing, ferramentas de leitura, adaptador IA e UI | Referências verificadas, fallback, sem ações externas |
| E | Validação integrada, correções e evidências | Produto local testável, documentação coerente e relatório |

Pode ajustar a ordem conforme dependências descobertas. Não parar para aprovar cada nome de arquivo, rota ou componente. Manter diff revisável e checkpoints de teste; execução ampla não significa commit gigante obrigatório.

### 8.2 Critérios de priorização após a primeira versão

- P0: vazamento, acesso cruzado, perda/corrupção de dados, autenticação quebrada, cobrança indevida, regressão que impede a jornada. Corrigir imediatamente ou bloquear a capacidade afetada.
- P1: erros de integração, dificuldade de uso, referências imprecisas, acessibilidade crítica, falha de build/CI, documentação que impede execução. Priorizar antes de publicar.
- P2: acabamento visual, paginação avançada, customização, busca semântica, integrações profundas e otimizações sem gargalo medido. Registrar e selecionar após uso.

## 9. Qualidade mínima e critérios de aceite

Não repetir todas as auditorias históricas por ritual. Executar as verificações relevantes no baseline, testes focados durante implementação e suíte completa antes da entrega quando o ambiente permitir. Não remover testes, relaxar assertions, aumentar sleeps, ocultar falhas ou registrar como aprovado o que não foi executado.

| Camada | Evidência esperada |
| --- | --- |
| Backend | pytest, contratos, validação, Ruff, transações e migrations; preservar suite existente |
| Banco real | PostgreSQL com migrations, dois owners, constraints, filtros/totais, vínculo sem duplicação, falha/rollback |
| OAuth e sessão | callback inválido/repetido, consentimento/escopo insuficiente, revogação, expiração, origem e acesso cruzado |
| Provedores | Fixtures HTTP/OIDC, timeout, quota, paginação, erro parcial, desconexão; CI sem credenciais reais |
| IA | Ferramentas limitadas, owner injetado, referências válidas, contexto hostil, custo/timeout/fallback, sem escrita |
| Frontend | lint, typecheck, build; desktop/mobile, estados de erro e acessibilidade básica |
| E2E | Regressão lista/Kanban e sessão; demo completa; duas sessões isoladas; fonte indisponível; reload |
| Smoke | Health API e banco, aplicação navegável, migrações aplicadas; Google/OpenAI real apenas se autorizados e configurados |
| CI | Workflow executável para PR/main; CI remota e merge dependem de autorização e execução efetiva |

### 9.1 Comandos de referência (adaptar à documentação atual)

```bash
# Inspeção segura na raiz
 git status --short --branch
 git remote -v
 git log -5 --oneline
 git fetch origin
 git rev-parse origin/main origin/feat/kanban
 git log --oneline origin/main..origin/feat/kanban
 git diff --stat origin/main...origin/feat/kanban
```

Não executar `pull`, `reset --hard`, `clean -fd`, rebase ou stash de alterações do usuário automaticamente. Usar branch/worktree dedicada a partir da referência mais avançada validada; sugestão `feat/athenas-integrated-mvp`, sem alterar a `feat/kanban` publicada. Se já houver branch equivalente, verificar e reaproveitar com segurança. Não exibir remotes que contenham credenciais; redigir resultados sensíveis.

```bash
# backend/; integração somente com banco de teste apropriado
uv sync --locked
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run alembic upgrade head --sql
# Após configurar e migrar banco descartável de teste:
uv run alembic check
ATHENAS_RUN_INTEGRATION=1 uv run pytest -m integration

# frontend/
pnpm install --frozen-lockfile
pnpm lint
pnpm typecheck
pnpm build

# Raiz: stack E2E isolada, conferir conflitos e volumes antes
# Não executar contra stack pessoal ou dados existentes.
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml up --build --wait
# frontend/
pnpm exec playwright install chromium
pnpm test:e2e
```

No PowerShell, definir `$env:ATHENAS_RUN_INTEGRATION = "1"` antes do pytest e remover a variável depois. Comandos e paths devem seguir a versão efetivamente encontrada. Se o ambiente não permitir instalar dependências ou executar algo, registrar exatamente o bloqueio e entregar o máximo verificável. Não destruir volumes; encerrar/remover somente recursos de teste criados para esta missão e comprovadamente descartáveis. Preservar a stack demo para validação humana quando possível.

### 9.2 Definition of Done da entrega integrada

- [ ] Todos os módulos P0 participam de uma jornada coerente e executável localmente.
- [ ] Tarefas, lista, Kanban e autenticação existentes preservados; não há regressões críticas conhecidas.
- [ ] Demo sem conta externa, sessão individual, dados fictícios e isolamento verificado.
- [ ] Calendar/Gmail/Chat e IA têm estados de origem transparentes; adaptadores reais implementados quando viáveis, sem alegação falsa de teste live.
- [ ] Briefing responde com referências reais do dataset autorizado; fallback e erro parcial preservam tarefas.
- [ ] Migrations seguras, verificações críticas e resultados reais documentados; ausência de falhas P0.
- [ ] README, arquitetura, roadmap e instruções de configuração refletem o estado atual, não o desejado.
- [ ] Link local testado, passos para executar, evidências de demo e lista curta de pendências por prioridade.
- [ ] Diff local revisado, sem segredos nem arquivos gerados indevidos; branch e alterações preservadas.

Uma entrega local candidata não é automaticamente release pública. A aprovação de CI remota, revisão de PR e autorização humana são gates adicionais de integração e publicação. Registrar `implementado`, `testado localmente`, `validado com provedor real`, `publicado` e `integrado na main` separadamente. Se houver blocker P0, dizer claramente que a candidata não está pronta para uso daquela capacidade, sem esconder progresso restante.

## 10. Portfólio orientado a recrutador técnico

### 10.1 Experiência de avaliação

| Tempo de avaliação (meta, não dado medido) | O que o recrutador deve conseguir |
| --- | --- |
| 30 segundos | Entender problema, proposta, status e tecnologias centrais pelo README |
| 2–3 minutos | Ver vídeo ou experimentar a demo, criar/mover tarefa e entender a visão integrada |
| 5–10 minutos | Ler arquitetura, contratos, testes e decisões com links diretos |
| Entrevista | Discutir transações, OAuth vs OIDC, autorização, BFF, integrações, trade-offs, falhas e evolução |

O README deve abrir com uma frase de produto, screenshot atualizado, link de demo real quando disponível (ou instrução local honesta), fluxo de uso, quickstart, arquitetura simples, comandos de testes, status de integrações e links para documentação. Versão em inglês do README/case é desejável após estabilizar a primeira versão; não duplicar todas as instruções sem manutenção. Links privados não são acessíveis ao recrutador sem permissão; decidir visibilidade e licença antes da publicação, revisar histórico e segredos. Nunca abrir o repositório automaticamente.

### 10.2 Evidências de competência

| Competência | Prova a destacar |
| --- | --- |
| Python e APIs | Endpoints, schemas, serviços, erro HTTP correto e documentação |
| SQL e modelagem | Migrations, constraints, índices, transações, ownership, planos de consulta medidos |
| Segurança | Sessão revogável, OIDC/PKCE, autorização granular e teste de dois usuários |
| Integração real | Consentimento, adaptadores, normalização, revogação, timeout e degradação |
| IA aplicada | Ferramentas tipadas, referências verificáveis, regras determinísticas, avaliação e limites |
| Qualidade | Testes úteis, PostgreSQL real, E2E e CI com link quando executada |
| Operação | Compose, configuração validada, health, logs sanitizados, plano de deploy e rollback |
| Produto | Jornada utilizável, demo sem credencial pessoal, decisões orientadas por feedback |

Na apresentação profissional, explicar também o que foi deliberadamente excluído e por quê. Não alegar números de cobertura, performance, usuários, economia, resultados de CI ou experiência profissional inexistentes. O desenvolvedor deve compreender as alterações produzidas pelo Codex; revisar pelo menos um fluxo completo de HTTP até PostgreSQL, uma autorização OAuth, uma ferramenta IA e um teste negativo antes da entrevista. O uso de IA de desenvolvimento não substitui capacidade de explicar e manter código.

## 11. Operação, publicação e refinamento após uso

Preparar publicação, mas não contratar ou efetuar deploy nesta missão. Proposta de ambiente: Next.js por HTTPS, API e PostgreSQL em rede privada, papéis de DB separados (aplicação/migrations), segredos injetados, migrations uma vez por release, health checks e logs estruturados sem dados privados. Para múltiplas réplicas, tirar a migration do startup e executar job único. Identificar imagem/release pelo SHA. Definir backup e teste de restauração em ambiente isolado, rollback de aplicação compatível com schema e limites de demo/IA. Não usar downgrade destrutivo como rollback automático.

Separar demo descartável de dados pessoais. Verificar política de dados, retenção e remoção de conta antes de abrir uso real. Verificar escopos OAuth e requisitos dos provedores, rotacionar segredos se necessário, revisar histórico antes de tornar público, definir licença e custo mensal com autorização. Não presumir hospedagem gratuita. Logs devem permitir diagnóstico sem vazar códigos OAuth, cookies, tokens ou mensagens.

Depois de testar o produto inteiro, registrar no máximo os principais problemas observados, com passos de reprodução, impacto, prioridade e critério de aceite. Usar feedback real (inclusive de outro usuário autorizado). Medir latência e consultas somente após baseline; por exemplo, dataset sintético de 1.000 e 10.000 tarefas, p50/p95, plano SQL e chamadas por página. Não prometer SLA sem medições; não introduzir cache, fila, cursor ou microserviço por antecipação.

## 12. Governança e modo de trabalho do Codex

A autonomia aprovada é de **implementação local dentro deste escopo**: inspeção, fetch de referências, branch/worktree local segura, alterações de código e documentação, dependências justificadas, migrations/testes em ambiente isolado, correções de bugs do escopo e execução da demo. Não pedir autorização para cada microdecisão reversível. Registrar hipóteses e seguir a solução simples.

Não executar `commit`, `push`, abrir/alterar PR, merge, rebase, reset destrutivo, tag, mudança de visibilidade, publicação, deploy ou contratação de serviço sem autorização explícita para cada operação. Não realizar novas chamadas externas pagas nem consentimento em nome do usuário. A publicação prévia da `feat/kanban` não autoriza novo push. Preparar diff, proposta de commits/PR e comandos para a autorização seguinte. Não bloquear o desenvolvimento local esperando a CI remota da base, mas não integrar/publicar sem ela.

Interromper apenas a operação afetada quando houver risco de dados/segredos, conflito destrutivo, necessidade de autorização, despesa ou bloqueio técnico sem alternativa segura. Continuar todos os módulos independentes. Preservar `.env`, volumes, bancos, branches e alterações de terceiros. Nunca usar acesso ou informação corporativa no projeto.

### 12.1 Relatório final objetivo da missão

| Campo | Conteúdo |
| --- | --- |
| Git | Branch, SHA base, diferença e status local; arquivos relevantes |
| Produto | Link local funcional, instruções de acesso e passos de teste |
| Matriz | Módulo × demo × código real × smoke real × pendências, sem misturar estados |
| Validações | Comandos, passed/failed/skipped reais, ambiente, erros e CI remota se existente |
| Dados | Migrations, ambiente/banco isolado, política de demo e evidência de preservação |
| Evidências | Capturas/vídeo sintéticos se gerados, principais contratos e trade-offs |
| Pendências | P0/P1/P2, reprodução, consequência, próximo passo; credenciais/configuração necessárias sem expor valores |
| Próxima autorização | Proposta de commits/PR/merge e publicação somente após revisão humana |

O prompt executor separado `ATHENAS_CODEX_MVP_INTEGRADO.md` operacionaliza os ciclos 1 e 2. Não transformar o primeiro checkpoint em uma entrega exclusivamente documental. A missão termina em software utilizável ou em uma candidata parcial explicitamente delimitada com todos os caminhos independentes concluídos.

## 13. Fontes e decisões desta revisão

### Referências primárias verificadas

- [Commit 70a9ac6](https://github.com/Lira-rev0/projeto-athenas/commit/70a9ac6a278581f1f2a937d68bb07ea604327376) e [comparação com a main](https://github.com/Lira-rev0/projeto-athenas/compare/c8a215148a78bc2081ca871efa2f5744e6ceb832...70a9ac6a278581f1f2a937d68bb07ea604327376).
- [README](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/README.md), [AGENTS](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/AGENTS.md), [produto](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/docs/product.md), [roadmap](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/docs/roadmap.md), [arquitetura](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/docs/architecture.md).
- [Kanban](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/frontend/src/app/kanban-board.tsx), [E2E do Kanban](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/frontend/e2e/kanban.spec.ts), [rotas de tarefas](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/backend/app/api/routes/tasks.py), [serviço de tarefas](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/backend/app/services/tasks.py), [autenticação](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/backend/app/api/routes/auth.py), [CI](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/.github/workflows/ci.yml).
- [Configuração OAuth](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/docs/google-oauth.md) e [demo](https://github.com/Lira-rev0/projeto-athenas/blob/70a9ac6a278581f1f2a937d68bb07ea604327376/docs/demo/README.md).
- Revisão 1.0 de `ATHENAS_GUIA_MESTRE_PORTFOLIO.md`, lida para preservar objetivos, arquitetura, segurança e critérios relevantes; novo escopo acordado na conversa e relato mais recente do Codex (12 testes, lint, TypeScript, build, push da feat/kanban, CI/merge pendentes, sem vídeo novo).

Referências oficiais a verificar ao implementar: [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect), [OAuth web](https://developers.google.com/identity/protocols/oauth2/web-server), [Calendar](https://developers.google.com/workspace/calendar/api), [Gmail](https://developers.google.com/workspace/gmail/api), [Google Chat](https://developers.google.com/workspace/chat), [OpenAI](https://platform.openai.com/docs), [pgvector](https://github.com/pgvector/pgvector). Não representam validação atual de políticas, preços ou disponibilidade de credenciais.

### Decisões propostas e limites

A nova estratégia integrada foi solicitada pelo responsável. Foram escolhidos, como defaults de execução reversíveis, a denominação v0.1, a branch local sugerida, a janela de 7 dias, o recorte de leitura, a demo por visitante isolada e os limites iniciais da IA. A opção por Google Chat real condicional, pgvector adiado e demo antes do refinamento profundo privilegia a entrega sem comprometer segurança. Nenhuma despesa, provedor, modelo pago, licença, alteração de visibilidade ou publicação está autorizada por este guia. Os limites podem ser revisados por evidências do produto.

**Regra final: primeiro entregar uma experiência integrada que realmente funciona. Depois corrigir os problemas que o uso revelou. Não confundir velocidade com ausência de controle, nem qualidade com perfeccionismo antes da primeira entrega.**
