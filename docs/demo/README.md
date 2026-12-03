# Demonstração do Athenas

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

O próximo incremento previsto no produto é a leitura dos próximos compromissos com autorização específica do Google Calendar.
