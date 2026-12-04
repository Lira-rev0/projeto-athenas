"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";

import { updateTask } from "@/app/actions";
import { ActionFeedback } from "@/app/task-form";
import { Deadline, TaskFilters } from "@/app/task-workspace";
import {
  initialActionState, taskListHref, taskPriorities, taskStatuses,
  type ColumnPages, type Task, type TaskPage, type TaskQuery, type TaskStatus,
} from "@/lib/tasks";

type Column = { status: TaskStatus; result: TaskPage | null };

export function KanbanBoard({ columns, pages, query }: {
  columns: Column[];
  pages: ColumnPages;
  query: TaskQuery;
}) {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const [dragging, setDragging] = useState<Task | null>(null);
  const [over, setOver] = useState<TaskStatus | null>(null);
  const [feedback, setFeedback] = useState(initialActionState);

  function finishDrag() {
    setDragging(null);
    setOver(null);
  }

  function move(task: Task, destination: TaskStatus) {
    if (pending || task.status === destination) return;
    const data = new FormData();
    data.set("task_id", task.id);
    data.set("operation", "status");
    data.set("status", destination);
    startTransition(async () => {
      const state = await updateTask(initialActionState, data);
      setFeedback(state.status === "success"
        ? { ...state, message: `“${task.title}” movida para ${taskStatuses[destination]}.` }
        : state);
    });
  }

  return (
    <section className="tasks-panel kanban" aria-labelledby="board-title">
      <div className="panel-heading">
        <h2 id="board-title">Quadro Kanban</h2>
        <button type="button" className="text-link" disabled={pending}
          onClick={() => startTransition(() => router.refresh())}>Atualizar quadro</button>
      </div>
      <p className="panel-description">Arraste uma tarefa entre colunas ou escolha o destino em Mover para.</p>
      <TaskFilters query={query} />
      <ActionFeedback state={pending ? { status: "idle", message: "Atualizando quadro…" } : feedback} />
      <div className="kanban-columns" aria-busy={pending}>
        {columns.map(({ status, result }) => {
          const last = result ? Math.ceil(result.total / result.page_size) : 0;
          const canDrop = dragging && dragging.status !== status && result && !pending;
          return (
            <section key={status} aria-labelledby={`lane-${status}`}
              className={`kanban-lane lane-${status}${canDrop && over === status ? " drop-target" : ""}`}
              onDragOver={(event) => {
                if (!canDrop) return;
                event.preventDefault();
                event.dataTransfer.dropEffect = "move";
                setOver(status);
              }}
              onDragLeave={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setOver(null);
              }}
              onDrop={(event) => {
                event.preventDefault();
                if (canDrop && dragging) move(dragging, status);
                finishDrag();
              }}>
              <div className="lane-heading">
                <h3 id={`lane-${status}`}>{taskStatuses[status]}</h3>
                {result && <span aria-label={`${result.total} tarefas`}>{result.total}</span>}
              </div>
              {!result ? <p className="lane-empty" role="alert">Falha ao carregar. Atualize o quadro.</p>
                : result.items.length === 0 ? <p className="lane-empty">Nenhuma tarefa</p>
                : <ul className="lane-cards">{result.items.map((task) => (
                  <li key={task.id}>
                    <article className="kanban-card" aria-labelledby={`board-task-${task.id}`}
                      draggable={!pending} onDragStart={(event) => {
                        event.dataTransfer.setData("text/plain", task.id);
                        event.dataTransfer.effectAllowed = "move";
                        setDragging(task);
                      }} onDragEnd={finishDrag}>
                      <span className={`priority priority-${task.priority}`}>
                        <span className="priority-dot" aria-hidden="true" />{taskPriorities[task.priority]}
                      </span>
                      <h4 id={`board-task-${task.id}`}>{task.title}</h4>
                      {task.description && <p className="task-description">{task.description}</p>}
                      {task.due_at && <p className="task-deadline">Prazo <Deadline value={task.due_at} /></p>}
                      <label className="move-task">
                        Mover para
                        <select value={task.status} disabled={pending} aria-label={`Mover ${task.title} para`}
                          onChange={(event) => move(task, event.target.value as TaskStatus)}>
                          {Object.entries(taskStatuses).map(([value, label]) =>
                            <option key={value} value={value}>{label}</option>)}
                        </select>
                      </label>
                    </article>
                  </li>
                ))}</ul>}
              {result && last > 1 && <nav className="lane-pages" aria-label={`Paginação: ${taskStatuses[status]}`}>
                {result.page > 1 && <Link href={taskListHref(query, { ...pages, [status]: result.page - 1 })}>Anterior</Link>}
                <span>{result.page} de {last}</span>
                {result.page < last && <Link href={taskListHref(query, { ...pages, [status]: result.page + 1 })}>Próxima</Link>}
              </nav>}
            </section>
          );
        })}
      </div>
    </section>
  );
}
