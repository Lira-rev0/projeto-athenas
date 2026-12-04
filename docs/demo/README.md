# Demonstração do Athenas

## Experimentar o workspace em três minutos

1. Na raiz do repositório, inicie a stack com o comando abaixo. Abra a [página de entrada](http://127.0.0.1:3500/login) e clique em **Entrar na demonstração**.
2. Em **Hoje**, escolha uma prioridade e confira o próximo compromisso. Em **Tarefas**, crie uma tarefa e abra **Kanban**. Mova o cartão para **Em andamento** e recarregue.
3. Consulte **Agenda**. Em **Mensagens**, selecione a tarefa criada em uma mensagem do Gmail e clique em **Associar tarefa**. O vínculo continua presente depois da recarga.
4. Leia o **Briefing**. Em **Assistente**, pergunte “Quais mensagens estão vinculadas a tarefas?” e abra uma das fontes. **Integrações** indica o modo de cada fonte. Clique em **Sair** para encerrar a visita.

```sh
docker compose --env-file demo.env -p athenas-integrated-demo -f compose.yaml -f compose.demo.yaml up --build --wait
```

Cada entrada em um novo contexto de navegador recebe uma conta sintética própria. Use uma janela privativa para experimentar o isolamento. O logout remove os dados daquela visita. Uma sessão vence por padrão após quatro horas. A próxima entrada limpa visitantes vencidos. O limite é de 200 visitantes ativos. Para pausar e retomar a demo, use o mesmo comando Compose com `stop` e depois `up -d --wait`.

[Captura de Hoje](mvp-hoje.png) · [Mensagens](mvp-mensagens.png) · [Assistente](mvp-assistente.png) · [Celular](mvp-celular.png) · [Vídeo do fluxo integrado](mvp-jornada.webm)

### Validação local desta revisão

Na branch `feat/athenas-integrated-mvp`, os 161 testes do backend passaram, incluindo 65 com PostgreSQL. Os 15 cenários do Chromium passaram contra builds de produção. A suíte cobriu as duas sessões isoladas, a persistência do Kanban e dos vínculos, o acesso às fontes das respostas, o layout de celular e o encerramento das sessões. Ruff, formatação, ESLint, TypeScript e build passaram. O Alembic chegou à revisão `0006_connectors` e confirmou a correspondência entre os modelos e o schema. A autenticação externa e os conectores foram exercitados com provedores de teste nesta rodada.

### Reproduzir as capturas integradas

Com a demo na porta 3500, execute em `frontend/` após instalar as dependências e o Chromium conforme o README.

```powershell
$env:CAPTURE_DEMO = "1"
pnpm exec playwright test --project=demo
Remove-Item Env:CAPTURE_DEMO
```

## Evidências da versão anterior do painel

[Vídeo do fluxo de tarefas](jornada.webm) · [Painel no computador](painel.png) · [Painel no celular](celular.png)

O vídeo acompanha a tarefa “Preparar a pauta de lançamento”. Ela começa em andamento. Ao salvar o status Concluída, a tarefa sai do filtro atual e o total de concluídas sobe de um para dois. O último clique abre as concluídas e mostra a tarefa na nova lista.

## Reproduzir localmente

Use Docker Compose, Node 24 e pnpm 12.4.1. A partir da raiz da árvore de trabalho, suba a stack de testes com seu banco próprio.

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml up --build --wait
cd frontend
pnpm install --frozen-lockfile
pnpm exec playwright install chromium
node scripts/capture-demo.mjs
```

O script entra pela interface na porta 3300 com o provedor de testes, confere a identidade fictícia, cria três tarefas, grava a interação e remove as tarefas que criou. Execute com a lista fictícia vazia e em um momento em que a suíte de navegador esteja parada. As imagens e o vídeo ficam em `docs/demo/`.

Para apresentar ao vivo, abra a interface, crie **Revisar a pauta** com prioridade **Alta**, use o contador **Pendentes** e altere o status para **Em andamento**. Abra o respectivo contador e recarregue a página para verificar a persistência. No celular, **Nova tarefa** leva o foco direto ao título. Para encerrar apenas a stack de demonstração, execute na raiz:

```sh
docker compose --env-file frontend/e2e/compose.env -p athenas-e2e -f compose.yaml -f compose.e2e.yaml stop
```

## Publicação

As capturas e o vídeo podem acompanhar o README no GitHub. Para uma demonstração pública interativa, a proposta é usar o Next.js atrás de HTTPS, com FastAPI e PostgreSQL em rede privada. O Compose padrão serve de referência para desenvolvimento local.

| Etapa | O que conferir antes de abrir ao público |
| --- | --- |
| Identidade | Cliente OAuth específico do ambiente, domínio HTTPS definitivo em `WEB_ORIGIN` e a mesma origem seguida de `/auth/google/callback` no Google Cloud. |
| Operação | Segredos injetados pelo ambiente, backup com restauração testada e Alembic aplicado uma única vez por versão. Usar credenciais de aplicação e de migration com privilégios apropriados. |
| Verificação | CI da revisão aprovada, saúde do banco, primeiro login, tarefa fictícia após recarga e logout. O simulador fica restrito à stack de testes. |
| Custo | A demonstração gravada usa a máquina local. Para hospedagem, orçar computação, banco, armazenamento de backups, domínio e tráfego antes de escolher um provedor e definir o teto mensal. |

Antes da publicação, mantenha uma cópia do banco e da chave de criptografia em armazenamento seguro e separado. Teste a restauração em um banco novo, execute a versão anterior sobre uma cópia compatível e valide login, acesso por proprietário e integridade dos vínculos. Se uma atualização falhar, restaure a imagem e o backup verificados. A demo pública também precisa de limites de requisições por origem, retenção monitorada e revisão do fluxo de consentimento.
