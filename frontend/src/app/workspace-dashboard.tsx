import Link from "next/link";
import { EventRow, IntegrationPrompt, MessagePreview, TaskRow } from "@/app/workspace-items";
import { formatDate, type Workspace } from "@/lib/workspace";

export function Dashboard({ data }: { data: Workspace }) {
  const { counts, tasks, events, messages } = data;
  const calendar = data.sources.find((source) => source.id === "calendar");
  const calendarReady = calendar?.status === "demo" || calendar?.status === "connected";
  return <>
    <section className="day-overview" aria-labelledby="day-heading">
      <div className="day-heading">
        <p className="day-date"><time dateTime={new Date().toISOString()}>{formatDate(new Date(), { weekday: "long", day: "numeric", month: "long" })}</time></p>
        <h1 id="day-heading">Hoje</h1>
        <Link href="/briefing" prefetch={false} className="briefing-shortcut">Ler briefing diário <span aria-hidden="true">→</span></Link>
      </div>
      <div className="day-stats">
        <Link href="/" prefetch={false}><strong>{counts.open}</strong><span>Tarefas abertas</span></Link>
        <Link href="/briefing" prefetch={false}><strong>{counts.overdue}</strong><span>Em atraso</span></Link>
        <Link href="/agenda" prefetch={false}><strong>{calendarReady ? events.length : "—"}</strong>
          <span>{calendarReady ? "Na agenda de 7 dias" : "Agenda indisponível"}</span></Link>
      </div>
    </section>
    <section className="briefing-strip" aria-labelledby="briefing-heading">
      <h2 id="briefing-heading">Briefing diário</h2>
      <p>{data.briefing.text}</p>
    </section>
    <div className="day-columns">
      <section className="workspace-card">
        <div className="card-heading"><h2>Tarefas prioritárias</h2><Link className="section-link" href="/" prefetch={false}>Ver tarefas <span aria-hidden="true">↗</span></Link></div>
        {tasks.length ? <ul className="item-list">{tasks.slice(0, 5).map(task => <TaskRow key={task.id} task={task} />)}</ul> :
          <p className="quiet-state">Nenhuma tarefa em aberto. <Link href="/#create-title">Criar tarefa</Link></p>}
      </section>
      <section className="workspace-card">
        <div className="card-heading"><h2>Próximos compromissos</h2><Link className="section-link" href="/agenda" prefetch={false}>Ver agenda <span aria-hidden="true">↗</span></Link></div>
        {events.length ? <ul className="item-list">{events.slice(0, 3).map(event => <EventRow key={event.id} event={event} link />)}</ul> :
          <IntegrationPrompt message={calendarReady ? "Nenhum compromisso disponível para os próximos sete dias." : calendar?.detail ?? "Agenda indisponível."} />}
      </section>
    </div>
    <section className="workspace-card dashboard-inbox">
      <div className="card-heading"><h2>Últimas mensagens</h2><Link href="/mensagens" prefetch={false} className="section-link">Ver mensagens <span aria-hidden="true">↗</span></Link></div>
      {messages.length ? <ul className="item-list">{messages.slice(0, 3).map(message =>
        <MessagePreview key={message.id} message={message} />)}</ul> : <IntegrationPrompt message="Nenhuma mensagem disponível." />}
    </section>
  </>;
}
