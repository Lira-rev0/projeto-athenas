"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useActionState, useEffect, useRef, useState, useSyncExternalStore, useTransition } from "react";

import { updateTask } from "@/app/actions";
import { ActionFeedback, TaskForm } from "@/app/task-form";
import { initialActionState, taskListHref, taskPriorities, taskStatuses, type Task, type TaskActionState, type TaskPage, type TaskQuery } from "@/lib/tasks";

const subscribeToClient = () => () => {};

function Deadline({ value }: { value: string }) {
  const isClient = useSyncExternalStore(subscribeToClient, () => true, () => false);
  const formatted = new Intl.DateTimeFormat("pt-BR", {
    dateStyle: "short",
    timeStyle: "short",
    ...(!isClient && { timeZone: "UTC" }),
  }).format(new Date(value));

  return <time dateTime={value}>{formatted}{!isClient && " UTC"}</time>;
}

export function CreateTaskForm() {
  return (
    <section className="create-panel" aria-labelledby="create-heading">
      <p className="eyebrow">UM PASSO DE CADA VEZ</p>
      <h2 id="create-heading">Nova tarefa</h2>
      <p className="panel-description">Registre o que precisa da sua atenção.</p>
      <TaskForm />
    </section>
  );
}

function TaskCard({ task, formAction, pending, onSaved }: {
  task: Task;
  formAction: (data: FormData) => void;
  pending: boolean;
  onSaved: (state: TaskActionState) => void;
}) {
  const [editing, setEditing] = useState(false);
  const editButton = useRef<HTMLButtonElement>(null);
  const restoreFocus = useRef(false);
  useEffect(() => {
    if (!editing && restoreFocus.current) {
      restoreFocus.current = false;
      editButton.current?.focus();
    }
  }, [editing]);
  function closeEditor() {
    restoreFocus.current = true;
    setEditing(false);
  }

  return (
    <li className={`task-card task-${task.status}`}>
      <article aria-labelledby={`task-${task.id}`}>
        <div className="task-badges">
          <span className={`badge status-${task.status}`}>{taskStatuses[task.status]}</span>
          <span className={`priority priority-${task.priority}`}><span className="priority-dot" aria-hidden="true" />{taskPriorities[task.priority]}</span>
        </div>
        <h3 id={`task-${task.id}`}>{task.title}</h3>
        {task.description && <p className="task-description">{task.description}</p>}
        {task.due_at && <p className="task-deadline">Prazo <Deadline value={task.due_at} /></p>}
        {editing ? (
          <TaskForm task={task} onCancel={closeEditor} onSaved={(state) => { closeEditor(); onSaved(state); }} />
        ) : (
          <div className="task-actions">
            <form action={formAction}>
              <input type="hidden" name="task_id" value={task.id} />
              <input type="hidden" name="operation" value="status" />
              <select key={task.status} aria-label={`Status de ${task.title}`} name="status" defaultValue={task.status} disabled={pending}>
                {Object.entries(taskStatuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
              <button type="submit" disabled={pending}>Salvar status</button>
            </form>
            <button ref={editButton} type="button" disabled={pending} aria-label={`Editar tarefa ${task.title}`} onClick={() => setEditing(true)}>Editar</button>
            <form action={formAction} onSubmit={(event) => {
              if (!window.confirm(`Excluir a tarefa “${task.title}”? Esta ação não pode ser desfeita.`)) event.preventDefault();
            }}>
              <input type="hidden" name="task_id" value={task.id} />
              <input type="hidden" name="operation" value="delete" />
              <button className="delete-button" type="submit" disabled={pending} aria-label={`Excluir tarefa ${task.title}`}>Excluir</button>
            </form>
          </div>
        )}
      </article>
    </li>
  );
}

function TaskFilters({ query }: { query: TaskQuery }) {
  return (
    <form className="task-filters" action="/" method="get" aria-label="Filtrar tarefas" key={`${query.status}-${query.priority}`}>
      <input type="hidden" name="page" value="1" />
      <input type="hidden" name="page_size" value={query.page_size} />
      <div>
        <label htmlFor="filter-status">Filtrar por status</label>
        <select id="filter-status" name="status" defaultValue={query.status ?? ""}>
          <option value="">Todos os status</option>
          {Object.entries(taskStatuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
      <div>
        <label htmlFor="filter-priority">Filtrar por prioridade</label>
        <select id="filter-priority" name="priority" defaultValue={query.priority ?? ""}>
          <option value="">Todas as prioridades</option>
          {Object.entries(taskPriorities).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
      <div className="filter-actions">
        <button type="submit">Aplicar filtros</button>
        <Link className="text-link" href={taskListHref({ page: 1, page_size: query.page_size })}>Limpar filtros</Link>
      </div>
    </form>
  );
}

export function TaskList({ tasks, query }: { tasks: TaskPage | null; query: TaskQuery }) {
  const router = useRouter();
  const [refreshing, startRefresh] = useTransition();
  const [feedback, setFeedback] = useState(initialActionState);
  const [, formAction, pending] = useActionState(async (previous: TaskActionState, data: FormData) => {
    const result = await updateTask(previous, data);
    setFeedback(result);
    return result;
  }, initialActionState);
  const lastPage = tasks ? Math.max(1, Math.ceil(tasks.total / tasks.page_size)) : 1;
  const filtered = Boolean(query.status || query.priority);

  return (
    <section className="tasks-panel" aria-labelledby="tasks-title" aria-busy={pending || refreshing}>
      <div className="panel-heading">
        <div>
          <p className="eyebrow">VISÃO GERAL</p>
          <h2 id="tasks-title">Suas tarefas {tasks && <span className="task-count">{tasks.total}</span>}</h2>
        </div>
        <button className="text-link" type="button" disabled={refreshing} onClick={() => startRefresh(() => router.refresh())}>Atualizar lista <span aria-hidden="true">↗</span></button>
      </div>
      <p className="panel-description">As mais recentes aparecem primeiro.</p>
      <TaskFilters query={query} />
      <ActionFeedback state={pending ? { status: "idle", message: "Salvando alteração…" } : feedback} />

      {tasks === null ? (
        <div className="empty-state error-state" role="alert">
          <span className="empty-mark" aria-hidden="true">!</span>
          <h3>Não foi possível carregar as tarefas.</h3>
          <p>Verifique se os serviços estão disponíveis e tente atualizar a lista.</p>
        </div>
      ) : tasks.items.length === 0 ? (
        <div className="empty-state">
          <span className="empty-mark" aria-hidden="true">✓</span>
          <h3>{filtered ? "Nenhuma tarefa com estes filtros." : "Espaço para o que vem a seguir."}</h3>
          <p>{filtered ? "Ajuste ou limpe os filtros para ver outras tarefas." : "Crie sua primeira tarefa para organizar os próximos passos."}</p>
        </div>
      ) : (
        <ul className="task-list">
          {tasks.items.map((task) => <TaskCard key={task.id} task={task} formAction={formAction} pending={pending} onSaved={setFeedback} />)}
        </ul>
      )}

      {tasks && <nav className="pagination" aria-label="Paginação de tarefas">
        {query.page > 1 ? <Link href={taskListHref({ ...query, page: query.page - 1 })}>Página anterior</Link> : <button type="button" disabled>Página anterior</button>}
        <span>Página {query.page} de {lastPage}</span>
        {query.page < lastPage ? <Link href={taskListHref({ ...query, page: query.page + 1 })}>Próxima página</Link> : <button type="button" disabled>Próxima página</button>}
      </nav>}
    </section>
  );
}
