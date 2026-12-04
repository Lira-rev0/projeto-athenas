import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { WorkspaceHeader } from "@/app/workspace-header";
import { Deadline } from "@/app/task-workspace";
import { requireSession } from "@/lib/auth";
import { taskRequest } from "@/lib/task-api";
import { taskPriorities, taskStatuses, type Task } from "@/lib/tasks";

export default async function TaskDetail({ params }: { params: Promise<{ id: string }> }) {
  const user = await requireSession();
  const { id } = await params;
  if (!/^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i.test(id)) notFound();
  let response: Response | undefined;
  try {
    response = await taskRequest(`/${id}`);
  } catch {
    // Render a recoverable error when the internal API is offline.
  }
  if (response?.status === 401) redirect("/login?erro=sessao");
  if (response?.status === 404) notFound();
  const task: Task | null = response?.ok ? await response.json() : null;
  return <main className="shell integrated-shell">
    <WorkspaceHeader user={user} current="tarefas" />
    <div className="intro"><h1>Detalhe da tarefa</h1><Link className="section-link" href="/">Voltar às tarefas</Link></div>
    {task ? <article className="workspace-card detail-card">
      <div className="task-badges"><span className={`badge status-${task.status}`}>{taskStatuses[task.status]}</span>
        <span className="priority">Prioridade {taskPriorities[task.priority].toLowerCase()}</span></div>
      <h2>{task.title}</h2>
      {task.description && <p className="answer-text">{task.description}</p>}
      <p className="task-deadline">{task.due_at ? <>Prazo <Deadline value={task.due_at} /></> : "Sem prazo definido"}</p>
    </article> : <p className="source-notice" role="alert">A tarefa está temporariamente indisponível.</p>}
  </main>;
}
