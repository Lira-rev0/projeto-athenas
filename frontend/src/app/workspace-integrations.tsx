import { AuthForm } from "@/app/auth-form";
import { sourceNames, type Source } from "@/lib/workspace";

const statusNames = {
  demo: "Demonstração", connected: "Disponível", disconnected: "Desconectado",
  unavailable: "Indisponível", planned: "Planejado",
};

const results: Record<string, string> = {
  conectado: "Integração conectada.",
  desconectado: "O acesso do projeto ao Google foi revogado. Agenda, Gmail e Chat foram desconectados.",
  "revogacao-pendente": "O acesso local foi removido. A revogação externa está pendente. Revise o acesso na sua conta Google.",
  cancelado: "Você cancelou a conexão.",
  tentativa: "Esta tentativa expirou ou já foi usada. Inicie uma nova conexão.",
  indisponivel: "A integração está indisponível. Confira a configuração ou tente novamente.",
  permissao: "O provedor não concedeu a permissão necessária.",
};

export function Integrations({ sources, demo, result }: { sources: Source[]; demo: boolean; result?: string }) {
  return <>
    {result && Object.hasOwn(results, result) && <p role="status" className="integration-notice">{results[result]}</p>}
    {demo && <p className="source-notice">Esta sessão usa agenda e mensagens fictícias. O assistente responde por regras locais.</p>}
    <div className="integration-grid">{sources.map((source) => {
      const google = source.id === "calendar" || source.id === "gmail" || source.id === "chat";
      const allowConnect = !demo && google && (source.can_connect ?? source.status === "disconnected");
      const allowDisconnect = !demo && google && (source.can_disconnect ?? source.status === "connected");
      return <section className="workspace-card integration-card" key={source.id}>
        <div className="card-heading"><h2>{sourceNames[source.id]}</h2>
          <span className={`source-status state-${source.status}`}>{statusNames[source.status]}</span></div>
        <p className="section-note">{source.detail}</p>
        {allowDisconnect && <p className="section-note">Ao desconectar, o Google revoga o acesso à Agenda, ao Gmail e ao Chat deste projeto juntos.</p>}
        {(allowConnect || allowDisconnect) && <div className="integration-controls">
          {allowConnect && <AuthForm action={`/integrations/${source.id}/connect`} label={allowDisconnect ? "Reconectar" : "Conectar"} pendingLabel="Abrindo o Google…" />}
          {allowDisconnect && <AuthForm action={`/integrations/${source.id}/disconnect`} label="Desconectar" pendingLabel="Desconectando…" />}
        </div>}
      </section>;
    })}</div>
  </>;
}
