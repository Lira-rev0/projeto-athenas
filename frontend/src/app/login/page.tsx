import { redirect } from "next/navigation";

import { AuthForm } from "@/app/auth-form";
import { googleAvailable, sessionProfile } from "@/lib/auth";

const messages = {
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
    googleAvailable(),
    searchParams,
  ]);
  if (profile && profile !== "unavailable") redirect("/");
  const error = typeof erro === "string" && Object.hasOwn(messages, erro)
    ? messages[erro as keyof typeof messages]
    : null;

  return (
    <main className="shell">
      <header className="masthead">
        <span className="brand">
          <span className="brand-mark" aria-hidden="true">A</span>
          ATHENAS
        </span>
      </header>
      <section className="tasks-panel login-panel" aria-labelledby="login-title">
        <h1 id="login-title">Entre no Athenas</h1>
        <p className="lead">
          Use sua conta Google para acessar suas tarefas. O Athenas solicita seu identificador,
          endereço de e-mail verificado e nome do perfil.
        </p>
        {error && <p className="feedback error" role="alert">{error}</p>}
        {configured === true ? (
          <AuthForm
            action="/auth/google"
            className="primary-button"
            label="Entrar com Google"
            pendingLabel="Abrindo o Google…"
          />
        ) : (
          <p className="feedback error" role={error ? undefined : "status"}>
            {configured === false
              ? "O login com Google ainda não está configurado neste ambiente."
              : "A configuração do login está temporariamente indisponível."}
          </p>
        )}
      </section>
    </main>
  );
}
