# Configuração do login com Google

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
