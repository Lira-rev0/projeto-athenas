import Link from "next/link";

import { AuthForm } from "@/app/auth-form";
import type { Profile } from "@/lib/auth";

const destinations = [
  ["hoje", "/hoje", "Hoje"],
  ["tarefas", "/", "Tarefas"],
  ["agenda", "/agenda", "Agenda"],
  ["mensagens", "/mensagens", "Mensagens"],
  ["briefing", "/briefing", "Briefing"],
  ["assistente", "/assistente", "Assistente"],
  ["integracoes", "/integracoes", "Integrações"],
] as const;

export function Brand() {
  return <Link className="brand" href="/hoje" prefetch={false} aria-label="Athenas, página inicial">
    <span className="brand-mark" aria-hidden="true">A</span> ATHENAS
  </Link>;
}

export function WorkspaceHeader({ user, current }: { user: Profile; current: string }) {
  return <header className="workspace-header">
    <div className="masthead">
      <Brand />
      <div className="account">
        {user.demo ? <span className="demo-marker">Demonstração</span> :
          <div className="account-profile">{user.display_name && <strong>{user.display_name}</strong>}
            <span>{user.email}</span></div>}
        <AuthForm action="/auth/logout" label="Sair" pendingLabel="Saindo…" />
      </div>
    </div>
    <nav className="workspace-nav" aria-label="Navegação principal">
      {destinations.map(([id, href, label]) => <Link key={id} href={href}
        prefetch={false} aria-current={id === current ? "page" : undefined}>{label}</Link>)}
    </nav>
  </header>;
}
