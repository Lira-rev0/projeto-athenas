import Link from "next/link";

import { taskPriorities, taskStatuses, type Task } from "@/lib/tasks";
import { formatDate, referenceHref, sourceNames, type Reference, type WorkspaceEvent, type Message } from "@/lib/workspace";

const kindNames = { task: "Tarefa", event: "Agenda", message: "Mensagem" };

export function References({ items }: { items: Reference[] }) {
  return <section className="references" aria-label="Fontes consultadas">
    <h3>Fontes consultadas</h3>
    {items.length ? <ul>{items.map((ref) => <li key={`${ref.kind}-${ref.id}`}>
      <Link prefetch={false} href={referenceHref(ref)}>
        <span>{kindNames[ref.kind]}</span> {ref.label}
      </Link>
    </li>)}</ul> : <p>Nenhum item disponível para esta resposta.</p>}
  </section>;
}

export function SourceGaps({ gaps }: { gaps: string[] }) {
  if (!gaps.length) return null;
  return <aside className="source-gaps"><h3>Limites desta consulta</h3><ul>
    {gaps.map((gap) => <li key={gap}>{gap}</li>)}
  </ul></aside>;
}

export function TaskRow({ task }: { task: Task }) {
  return <li className="priority-row">
    <span className={`priority-rail rail-${task.priority}`} aria-hidden="true" />
    <div><Link prefetch={false} className="row-title" href={`/tarefas/${task.id}`}>{task.title}</Link>
      <p className="row-meta">{taskStatuses[task.status]} · Prioridade {taskPriorities[task.priority].toLowerCase()}
        {task.due_at && <> · Prazo <time dateTime={task.due_at}>{formatDate(task.due_at, { day: "2-digit", month: "short" })}</time></>}
      </p></div>
  </li>;
}

export function EventRow({ event, link = false }: { event: WorkspaceEvent; link?: boolean }) {
  const zone = event.all_day ? "UTC" : undefined;
  const start = new Date(event.start);
  // Calendar uses an exclusive end date for all-day events.
  const end = new Date(new Date(event.end).getTime() - (event.all_day ? 1 : 0));
  const date = (value: Date) => formatDate(value, { dateStyle: "short" }, zone);
  const time = (value: Date) => formatDate(value, { hour: "2-digit", minute: "2-digit" });
  const sameDay = date(start) === date(end);
  const when = event.all_day ? (sameDay ? "Dia inteiro" : `Dia inteiro · até ${date(end)}`)
    : `${time(start)} – ${sameDay ? "" : date(end) + " "}${time(end)}`;
  return <li className="event-row" id={link ? undefined : `evento-${event.id}`}>
    <time className="date-tile" dateTime={event.start}>
      <strong>{formatDate(start, { day: "2-digit" }, zone)}</strong>
      <span>{formatDate(start, { month: "short" }, zone).replace(".", "")}</span>
    </time>
    <div>{link ? <Link prefetch={false} className="row-title" href={`/agenda#evento-${encodeURIComponent(event.id)}`}>{event.title}</Link>
      : <h3>{event.title}</h3>}
      <p className="row-meta">{formatDate(start, { weekday: "short" }, zone)} · {when}</p>
    </div>
  </li>;
}

export function MessagePreview({ message }: { message: Message }) {
  return <li className="message-preview">
    <span className={`source-tag tag-${message.source}`}>{sourceNames[message.source]}</span>
    <div><Link prefetch={false} className="row-title" href={`/mensagens#mensagem-${encodeURIComponent(message.id)}`}>{message.subject}</Link>
      <p className="row-meta">{message.sender}</p></div>
  </li>;
}

export function IntegrationPrompt({ message }: { message: string }) {
  return <p className="quiet-state">{message} <Link className="inline-link" prefetch={false} href="/integracoes">Ver integrações</Link></p>;
}
