import { redirect } from "next/navigation";

import { AuthForm } from "@/app/auth-form";
import { Brand } from "@/app/workspace-header";
import { loginOptions, sessionProfile } from "@/lib/auth";

const messages = {
  lotado: "Todas as sessões de demonstração estão ocupadas. Tente novamente em alguns minutos.",
  configuracao: "O login solicitado está desativado neste ambiente.",
  cancelado: "A entrada foi cancelada. Você pode tentar novamente.",
  identidade: "Não foi possível confirmar sua identidade com o Google. Tente novamente.",
  tentativa: "Esta tentativa de entrada é inválida, expirou ou já foi usada. Inicie outra abaixo.",
  sessao: "Sua sessão expirou ou foi encerrada. Entre novamente para acessar suas tarefas.",
  servico: "O serviço de autenticação está indisponível. Tente novamente em instantes.",
};

export default async function Login({
  searchParams,
}: {
  searchParams: Promise<{ erro?: string | string[] }>;
}) {
  const [profile, configured, { erro }] = await Promise.all([
    sessionProfile(),
    loginOptions(),
    searchParams,
  ]);
  if (profile && profile !== "unavailable") redirect("/hoje");
  const error = typeof erro === "string" && Object.hasOwn(messages, erro)
    ? messages[erro as keyof typeof messages]
    : null;

  return (
    <main className="shell">
      <header className="masthead">
        <Brand />
      </header>
      <section className="tasks-panel login-panel entry-panel" aria-labelledby="login-title">
        <h1 id="login-title">Entre no Athenas</h1>
        {error && <p className="feedback error" role="alert">{error}</p>}
        {configured?.demo && <div className="entry-option">
          <h2>Experimentar com dados fictícios</h2>
          <p>Explore tarefas, agenda e mensagens em uma sessão exclusiva. As alterações feitas aqui ficam nesta demonstração.</p>
          <AuthForm action="/auth/demo" className="primary-button" label="Entrar na demonstração" pendingLabel="Preparando sua sessão…" />
        </div>}
        {configured?.google ? <div className="entry-option">
          <h2>Acessar minha conta</h2>
          <p>O Athenas solicita seu identificador, endereço de e-mail verificado e nome do perfil.</p>
          <AuthForm
            action="/auth/google"
            className="primary-button"
            label="Entrar com Google"
            pendingLabel="Abrindo o Google…"
          /></div>
        : !configured?.demo && (
          <p className="feedback error" role={error ? undefined : "status"}>
            {configured
              ? "O login com Google ainda não está configurado neste ambiente."
              : "A configuração do login está temporariamente indisponível."}
          </p>
        )}
      </section>
    </main>
  );
}
