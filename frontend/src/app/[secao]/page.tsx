import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { Assistant } from "@/app/workspace-assistant";
import { ChatConversations } from "@/app/chat-conversations";
import { Dashboard } from "@/app/workspace-dashboard";
import { WorkspaceHeader } from "@/app/workspace-header";
import { Integrations } from "@/app/workspace-integrations";
import { EventRow, IntegrationPrompt, References, SourceGaps } from "@/app/workspace-items";
import { MessageCard } from "@/app/workspace-messages";
import { requireSession } from "@/lib/auth";
import { listTasks } from "@/lib/task-api";
import { readChatChoices, readWorkspace } from "@/lib/workspace-api";
import { sourceNames, type Source } from "@/lib/workspace";

const sections = {
  hoje: "Hoje", agenda: "Agenda", mensagens: "Mensagens", briefing: "Briefing diário",
  assistente: "Assistente", integracoes: "Integrações",
} as const;

function Notice({ sources }: { sources: Source[] }) {
  const missing = sources.filter((source) => !["connected", "demo"].includes(source.status));
  if (!missing.length) return null;
  return <aside className="source-notice" aria-label="Disponibilidade das fontes">
    {missing.map((source) => <p key={source.id}><strong>{sourceNames[source.id]}</strong> · {source.detail}</p>)}
    <Link href="/integracoes" prefetch={false}>Gerenciar integrações</Link>
  </aside>;
}

type PageProps = {
  params: Promise<{ secao: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export const dynamic = "force-dynamic";

export default async function WorkspacePage({ params, searchParams }: PageProps) {
  const [{ secao }, query] = await Promise.all([params, searchParams]);
  if (!Object.hasOwn(sections, secao)) notFound();
  const user = await requireSession();
  const selection = Number(query.pagina_tarefas);
  const pickerPage = Number.isSafeInteger(selection) && selection > 0 && selection <= 2_147_483_647 ? selection : 1;
  const [data, options] = await Promise.all([
    readWorkspace(), secao === "mensagens" ? listTasks({ page: pickerPage, page_size: 50 }) : null,
  ]);
  if (options === "authentication-required") redirect("/login?erro=sessao");
  const optionPages = options ? Math.max(1, Math.ceil(options.total / options.page_size)) : 1;
  if (secao === "mensagens" && options && pickerPage > optionPages) redirect(`/mensagens?pagina_tarefas=${optionPages}`);
  const title = sections[secao as keyof typeof sections];
  const chatConfigured = secao === "integracoes" && !data?.demo && data?.sources.some(source => source.id === "chat" && source.can_disconnect);
  const chatToken = typeof query.pagina_chat === "string" && query.pagina_chat.length <= 2048 ? query.pagina_chat : "";
  const chatChoices = chatConfigured ? await readChatChoices(chatToken) : null;
  return <main className="shell integrated-shell">
    <WorkspaceHeader current={secao} user={user} />
    {(secao !== "hoje" || !data) && <div className="intro integrated-intro"><h1>{title}</h1>
      {secao === "agenda" && <span className="period-label">Próximos 7 dias · Horário de Brasília</span>}
    </div>}
    {!data ? <section className="workspace-card" role="alert"><h2>Não foi possível carregar este espaço.</h2>
      <p className="section-note">Tente novamente em instantes. <Link href="/">Abrir tarefas</Link></p>
      <a href={`/${secao}`}>Tentar novamente</a></section> : <>
      {secao === "hoje" && <Dashboard data={data} />}
      {secao === "agenda" && <>
        <Notice sources={data.sources.filter(source => source.id === "calendar")} />
        <section className="workspace-card agenda-card"><h2>Compromissos</h2>
          {data.events.length ? <ul className="item-list">{data.events.map(event => <EventRow key={event.id} event={event} />)}</ul>
            : <IntegrationPrompt message="Não há compromissos disponíveis nesta janela." />}
        </section></>}
      {secao === "mensagens" && <>
        <Notice sources={data.sources.filter(source => source.id === "gmail" || source.id === "chat")} />
        {options && optionPages > 1 && <nav className="picker-pages" aria-label="Páginas de tarefas para associar">
          <span>Tarefas para associar · Página {pickerPage} de {optionPages}</span>
          {pickerPage > 1 && <Link href={`/mensagens?pagina_tarefas=${pickerPage - 1}`}>Tarefas anteriores</Link>}
          {pickerPage < optionPages && <Link href={`/mensagens?pagina_tarefas=${pickerPage + 1}`}>Próximas tarefas</Link>}
        </nav>}
        {data.messages.length ? <div className="inbox-grid">{data.messages.map(message => <MessageCard key={message.id}
          message={message} tasks={options?.items.map(({ id, title }) => ({ id, title })) ?? null} />)}</div>
          : <section className="workspace-card"><IntegrationPrompt message="Nenhuma mensagem disponível." /></section>}
      </>}
      {secao === "briefing" && <section className="workspace-card briefing-card"><div className="card-heading"><h2>Resumo do dia</h2>
        <span className="mode-label">Por regras</span></div>
        <p className="answer-text">{data.briefing.text}</p>
        <References items={data.briefing.references} /><SourceGaps gaps={data.briefing.gaps} />
        <Link href="/assistente" prefetch={false} className="section-link">Fazer uma pergunta <span aria-hidden="true">→</span></Link>
      </section>}
      {secao === "assistente" && <Assistant demo={data.demo} openai={data.sources.some(source => source.id === "openai" && source.status === "connected")} />}
      {secao === "integracoes" && <Integrations sources={data.sources} demo={data.demo} result={typeof query.resultado === "string" ? query.resultado : undefined} />}
      {chatConfigured && <ChatConversations choices={chatChoices} paginated={Boolean(chatToken)} />}
    </>}
  </main>;
}
