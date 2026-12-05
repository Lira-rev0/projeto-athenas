# Login, consentimento Google e contexto do assistente

O Athenas usa um cliente OAuth **Aplicativo da Web** para autenticar a conta Google e criar uma sessão própria. O consentimento solicita os escopos `openid email profile` para identificar a conta, consultar o endereço de e-mail verificado e mostrar o nome do perfil. [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect)

## Criação do cliente no Google Cloud

1. Abra o projeto correto no Google Cloud Console e acesse **Google Auth Platform**.
2. Configure **Branding** com o nome Athenas, e-mail de suporte e contato do desenvolvedor. Em **Audience**, escolha o público. Para um projeto externo em teste, inclua a conta autorizada na lista de usuários de teste.
3. Em **Data Access**, revise os escopos de identidade `openid`, `email` e `profile`.
4. Em **Clients**, crie um cliente do tipo **Web application**. Em **Authorized redirect URIs**, cadastre a URI exata do ambiente. A troca do código ocorre no FastAPI, por isso o fluxo usa a lista de URIs de redirecionamento.
5. Copie o ID e o segredo para a configuração privada do backend e reinicie a API. [Guia OAuth para aplicações web do Google](https://developers.google.com/identity/protocols/oauth2/web-server)

| Ambiente | `WEB_ORIGIN` | URI de redirecionamento cadastrada |
| --- | --- | --- |
| Desenvolvimento | `http://localhost:3000` | `http://localhost:3000/auth/google/callback` |
| Produção, exemplo | `https://athenas.example.com` | `https://athenas.example.com/auth/google/callback` |

Acesse o Next.js pelo mesmo host e porta que cadastrou. Se mudar a porta, atualize os dois valores. O callback é um endereço do Next.js, inclusive quando o FastAPI roda em outro host ou container.

### Ambiente local isolado na porta 3400

Quando as portas padrão estiverem ocupadas, a configuração local pode usar
`FRONTEND_PORT=3400`, `BACKEND_PORT=8400`, `POSTGRES_PORT=5434` e
`WEB_ORIGIN=http://localhost:3400`. Nesse caso, cadastre no mesmo cliente OAuth
cujo ID está no `.env` a URI de redirecionamento exata:

```text
http://localhost:3400/auth/google/callback
```

Inicie com `docker compose -p athenas-google-real up --build --wait` e acesse
`http://localhost:3400/login`. Esse projeto Compose possui volume próprio;
não reutiliza automaticamente as tarefas dos outros ambientes.

Se o Google mostrar `400: redirect_uri_mismatch`, compare o parâmetro
`redirect_uri` da solicitação com **URIs de redirecionamento autorizados** em
Google Auth Platform → Clientes. Protocolo, host, porta, caminho e barra final
precisam coincidir. `localhost` e `127.0.0.1` são valores diferentes. Cadastrar
somente uma origem JavaScript não cadastra o callback. Salve no cliente correto,
aguarde a atualização da configuração do Google e inicie outra tentativa pelo
botão do Athenas. Não compartilhe a URL completa de autorização, cookies ou códigos.

Se mudar `WEB_ORIGIN` ou as credenciais no `.env`, recrie o backend pelo Compose;
um simples `docker restart` mantém as variáveis antigas do container.

## Variáveis

Copie `.env.example` para `.env` na raiz na primeira execução. O backend recebe as variáveis pelo Compose ou lê o `.env` no modo local.

| Variável | Valor |
| --- | --- |
| `GOOGLE_CLIENT_ID` | ID do cliente de aplicativo web |
| `GOOGLE_CLIENT_SECRET` | Segredo do cliente, disponível somente para o backend |
| `WEB_ORIGIN` | Origem pública do Next.js, com esquema, host e porta quando necessário |
| `SESSION_MAX_AGE` | Expiração absoluta em segundos. O padrão é 28.800 e o intervalo aceito é de 60 a 604.800 |
| `API_BASE_URL` | Endereço privado do FastAPI para o servidor Next.js. Em Docker é `http://backend:8000` |

Com ID ou segredo ausente, a tela informa que a entrada está desabilitada. A API recusa callbacks de login e exige uma sessão válida para acessar tarefas. O Compose E2E usa valores fictícios e um provedor local presente apenas na stack de testes.

## Produção e rotação

- Sirva o Next.js por HTTPS e preserve a origem pública no proxy. Mantenha o FastAPI e o PostgreSQL em rede privada, com acesso externo à aplicação pelo Next.js. A configuração de origem por HTTP é aceita apenas para loopback.
- Injete o segredo no backend por um gerenciador de segredos. Separe os clientes e segredos de desenvolvimento e produção. Ao rotacionar, gere um segredo para o mesmo cliente no Google Cloud, atualize a configuração do backend, valide uma nova entrada autorizada e desative o segredo anterior.
- O backend é iniciado com `--no-access-log` no Compose e nos comandos locais documentados. No proxy e na observabilidade, omita a query de `/auth/google/callback` e os campos de credenciais, cookies e tokens. Evite registrar corpos da troca OAuth.
- O logout revoga o token apresentado. Para revogação administrativa por conta, um operador autorizado pode preencher `auth_sessions.revoked_at` para as sessões ativas do UUID local. A alteração passa a valer nas próximas consultas de autenticação.

## Validação manual com conta autorizada

1. Suba a stack e abra [o endereço local](http://localhost:3000/login).
2. Entre com a conta Google autorizada e confira nome e e-mail após o retorno ao Athenas.
3. Crie uma tarefa fictícia, recarregue a página e confirme que continua autenticado. Se houver outra conta de teste autorizada, confira que ela vê somente suas próprias tarefas.
4. Use **Sair** e abra a página inicial novamente. Confirme o redirecionamento para o login. Em HTTPS, confira `Secure`, `HttpOnly` e `SameSite=Lax` no painel de cookies do navegador.

## Autorizar Agenda e Gmail

Depois do login, abra **Integrações** e autorize cada fonte. O Athenas confirma que a conta selecionada no Google tem o mesmo `sub` da sessão. A tentativa dura cinco minutos. O banco guarda o hash do estado e o vínculo com a sessão e a fonte. A troca usa PKCE S256. [Consentimento OAuth](https://developers.google.com/identity/protocols/oauth2/web-server) · [Identificador de conta](https://developers.google.com/identity/openid-connect/reference)

1. No ambiente real de testes, habilite Calendar API e Gmail API em um projeto destinado aos conectores. Configure as contas de teste e um cliente Web para os conectores. Para isolar a revogação da autorização de login, use um projeto de conectores separado do projeto de identidade.
2. Cadastre `{WEB_ORIGIN}/integrations/calendar/callback` e `{WEB_ORIGIN}/integrations/gmail/callback` nesse cliente. A URI pública aponta para o Next.js. Configure o proxy para omitir as queries dos callbacks nos logs.
3. Defina `GOOGLE_CONNECTOR_CLIENT_ID`, `GOOGLE_CONNECTOR_CLIENT_SECRET` e `CONNECTOR_TOKEN_KEY` no ambiente privado do backend. A chave Fernet tem 32 bytes aleatórios codificados em Base64 URL-safe. Gere-a com `cryptography.fernet.Fernet.generate_key()` e armazene-a em um gerenciador de segredos. O Compose injeta os valores no serviço backend. A execução local com uvicorn também lê o arquivo privado `.env` da raiz.
4. Autorize **Agenda** ou **Gmail** pela interface. Para o teste manual de Agenda, prepare uma ocorrência recorrente, um compromisso de dia inteiro e um cancelado. Para o teste de Gmail, marque com estrela uma mensagem pessoal de teste. Confira leitura, vínculo, recarga, remoção do vínculo e desconexão. A validação automatizada usa respostas HTTP e identidades fictícias.

| Fonte | Permissão solicitada além de `openid` | Dados mostrados |
| --- | --- | --- |
| Calendar | `calendar.events.owned.readonly` | Agenda principal. Compromissos em andamento e futuros até o fim da janela de sete dias no fuso configurado. O servidor expande recorrências, omite cancelados e preserva datas civis nos eventos de dia inteiro. Até três páginas de 25 eventos. [Events.list](https://developers.google.com/workspace/calendar/api/v3/reference/events/list) |
| Gmail | `gmail.metadata` | Até cinco mensagens com estrela. A projeção lê remetente, assunto e data por identificador. A seleção usa o rótulo `STARRED`. [Messages.list](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list) · [Messages.get](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get) |
| Google Chat | `chat.spaces.readonly` e `chat.messages.readonly` | Seleção explícita de até cinco conversas por proprietário. Até cinco mensagens dos últimos sete dias por conversa. O texto é abreviado a 240 caracteres e renderizado como texto. [Spaces.messages.list](https://developers.google.com/workspace/chat/api/reference/rest/v1/spaces.messages/list) |

### Conectar Google Chat

No cliente Web dos conectores, cadastre também `{WEB_ORIGIN}/integrations/chat/callback`. Para a instalação local, use `http://localhost:3400/integrations/chat/callback`. Habilite Google Chat API e inclua `https://www.googleapis.com/auth/chat.spaces.readonly` e `https://www.googleapis.com/auth/chat.messages.readonly` no consentimento. O app exige ambos os escopos antes de guardar a conexão. Em **Integrações**, clique em **Conectar** no cartão Google Chat e conclua o consentimento na mesma conta do login.

Em **Conversas do Google Chat**, use **Incluir** para escolher as conversas. A lista pagina de 25 em 25 e mantém as escolhas existentes visíveis. Conversas diretas e grupos aparecem depois de terem mensagens. Remover uma conversa elimina seus vínculos com tarefas. Desconectar o projeto elimina todas as seleções e vínculos das fontes desconectadas. A API valida acesso ao espaço, proprietário e seleção antes de permitir um vínculo. O banco guarda identificadores de seleção e de vínculos. Texto, remetente e data são consultados sob demanda.

O Google documenta uma conta Workspace nos pré-requisitos do guia de autenticação do Chat. Em um teste local com conta pessoal, foi possível autorizar o Chat, selecionar uma conversa, ler mensagens e reabrir o vínculo com uma tarefa após recarregar a página. Uma recusa do provedor fica visível na seleção de conversas e preserva os demais módulos. [Autenticação de usuário no Chat](https://developers.google.com/workspace/chat/authenticate-authorize-chat-user) · [Listagem de espaços](https://developers.google.com/workspace/chat/api/reference/rest/v1/spaces/list)

Os access e refresh tokens ficam em um envelope autenticado que contém proprietário, fonte e expiração. Backups do banco e da chave exigem controles de acesso distintos. A rotação da chave nesta versão consiste em desconectar os conectores com a chave anterior, trocar a chave e obter novo consentimento. Ao desconectar uma fonte, a revogação confirmada pelo Google abrange o projeto inteiro. O Athenas remove então as conexões de Calendar, Gmail e Chat, as seleções de conversas e os vínculos de mensagens daquele usuário. Em uma falha de revogação, a credencial local da fonte é removida e a interface orienta a revisar o acesso na conta Google. [Revogação no Google](https://developers.google.com/identity/protocols/oauth2/web-server#tokenrevoke)

O banco persiste vínculos solicitados pelo usuário como identificadores de mensagem e de tarefa. Assunto, remetente e detalhes de eventos são lidos sob demanda. A publicação para usuários externos exige verificar os requisitos de escopos restritos, consentimento, política de privacidade e eventual avaliação de segurança aplicáveis ao Gmail. A demonstração utiliza somente fontes sintéticas. [Escopos Gmail](https://developers.google.com/workspace/gmail/api/auth/scopes) · [Política de dados do Workspace](https://developers.google.com/workspace/workspace-api-user-data-developer-policy) · [Verificação de escopos restritos](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification)

## OpenAI e dados autorizados

O backend aceita `OPENAI_ENABLED=true`, `OPENAI_API_KEY` e `OPENAI_MODEL` para uma conta com orçamento autorizado. Escolha no seu projeto um modelo que suporte saída estruturada na Responses API. Com o consentimento específico da pergunta, o adaptador transmite até 400 caracteres da pergunta e até dez tarefas do Athenas, com título abreviado, prioridade, estado e prazo. Calendar, Gmail e Chat ficam fora desse contexto. O modelo recebe índices locais e o servidor valida cada índice e reconstitui as referências pelo proprietário. O backend usa `store=false` e solicita até 256 tokens de saída. [Responses API](https://developers.openai.com/api/reference/resources/responses/methods/create)

O adaptador faz uma requisição por pergunta, com até duas simultâneas por processo. A configuração padrão permite 20 chamadas por dia UTC por processo e timeout HTTP de oito segundos. Ajuste `OPENAI_DAILY_CALLS` e `OPENAI_TIMEOUT_SECONDS` no backend para modificar esses limites. A cota em memória reinicia com o processo. Antes de liberar acesso real, configure o controle de consumo do projeto e valide com uma conta e orçamento autorizados. Falta de referências válidas, timeout, quota ou configuração aciona o assistente por regras. A validação local desse adaptador usa somente respostas simuladas.
