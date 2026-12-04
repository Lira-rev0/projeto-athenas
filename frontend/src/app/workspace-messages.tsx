"use client";

import Link from "next/link";
import { useActionState } from "react";
import { ActionFeedback } from "@/app/task-form";
import { changeMessageLink } from "@/app/workspace-actions";
import { initialActionState, type Task } from "@/lib/tasks";
import { formatDate, sourceNames, type Message } from "@/lib/workspace";

export function MessageCard({ message, tasks }: { message: Message; tasks: Pick<Task, "id" | "title">[] | null }) {
  const [feedback, action, pending] = useActionState(changeMessageLink, initialActionState);
  const candidates = tasks?.filter((task) => !message.task_ids.includes(task.id)) ?? [];
  return <article className="workspace-card inbox-card" id={`mensagem-${message.id}`} aria-labelledby={`subject-${message.id}`}>
    <div className="message-dateline">
      <span className={`source-tag tag-${message.source}`}>{sourceNames[message.source]}</span>
      <time dateTime={message.received_at}>{formatDate(message.received_at, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" })}</time>
    </div>
    <h2 id={`subject-${message.id}`}>{message.subject}</h2>
    <p className="row-meta">{message.sender}</p>
    {message.linked_tasks.length > 0 && <ul className="linked-tasks">{message.linked_tasks.map((task) =>
      <li key={task.id}><Link href={`/tarefas/${task.id}`} prefetch={false}>{task.title}</Link>
        <form action={action}>
          <input type="hidden" name="message_id" value={message.id} />
          <input type="hidden" name="task_id" value={task.id} />
          <input type="hidden" name="operation" value="unlink" />
          <button type="submit" className="text-link" disabled={pending} aria-label={`Remover vínculo com ${task.title}`}>Remover vínculo</button>
        </form>
      </li>)}</ul>}
    {candidates.length > 0 ? <form action={action} className="link-form">
      <input type="hidden" name="message_id" value={message.id} />
      <input type="hidden" name="operation" value="link" />
      <label htmlFor={`task-choice-${message.id}`}>Vincular a uma tarefa</label>
      <div><select id={`task-choice-${message.id}`} name="task_id" required defaultValue="" disabled={pending}
        aria-label={`Tarefa para associar a ${message.subject}`}>
        <option value="">Selecione uma tarefa</option>
        {candidates.map((task) => <option value={task.id} key={task.id}>{task.title}</option>)}
      </select>
      <button type="submit" disabled={pending}>Associar tarefa</button></div>
    </form> : <p className="quiet-state">{tasks === null ? "A lista de tarefas está indisponível." :
      tasks.length ? "Todas as tarefas desta página já estão associadas." : <>Nenhuma tarefa disponível. <Link href="/#create-title">Criar tarefa</Link></>}</p>}
    <ActionFeedback state={pending ? { status: "idle", message: "Atualizando vínculo…" } : feedback} />
  </article>;
}
