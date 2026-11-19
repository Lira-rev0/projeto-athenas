"use client";

import { useActionState, useEffect, useRef, useState } from "react";

import { createTask, updateTask } from "@/app/actions";
import { initialActionState, taskPriorities, taskStatuses, type Task, type TaskActionState } from "@/lib/tasks";

const emptyFields = { title: "", description: "", priority: "media", status: "pendente", due_local: "" };

function localDeadline(value: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60_000).toISOString().slice(0, 19);
}

export function ActionFeedback({ state }: { state: TaskActionState }) {
  return <p className={`feedback ${state.status}`} role="status" aria-live="polite">{state.message}</p>;
}

export function TaskForm({ task, onSaved, onCancel }: {
  task?: Task;
  onSaved?: (state: TaskActionState) => void;
  onCancel?: () => void;
}) {
  const [initialFields] = useState(() => task ? {
    title: task.title,
    description: task.description ?? "",
    priority: task.priority,
    status: task.status,
    due_local: localDeadline(task.due_at),
  } : emptyFields);
  const [fields, setFields] = useState(initialFields);
  const titleInput = useRef<HTMLInputElement>(null);
  const prefix = task ? `edit-${task.id}` : "create";
  const editingTask = Boolean(task);

  useEffect(() => {
    if (editingTask) titleInput.current?.focus();
  }, [editingTask]);

  const [state, formAction, pending] = useActionState(
    async (previous: TaskActionState, data: FormData): Promise<TaskActionState> => {
      const localDue = String(data.get("due_local") ?? "");
      data.delete("due_local");
      // datetime-local may omit zero seconds; compare instants rather than formatting.
      const deadlineChanged = localDue
        ? new Date(localDue).getTime() !== new Date(initialFields.due_local).getTime()
        : Boolean(initialFields.due_local);
      // Omit an unchanged deadline, preserving its original precision and instant.
      if (!task || deadlineChanged) {
        if (localDue && Number.isNaN(new Date(localDue).getTime())) {
          return { status: "error", message: "Informe um prazo válido." };
        }
        data.set("due_at", localDue ? new Date(localDue).toISOString() : "");
      }
      if (task) {
        for (const name of ["title", "description", "priority", "status"] as const) {
          if (String(data.get(name) ?? "") === initialFields[name]) data.delete(name);
        }
        data.set("task_id", task.id);
        data.set("operation", "edit");
      }
      const result = await (task ? updateTask(previous, data) : createTask(previous, data));
      if (result.status === "success") {
        if (!task) setFields(emptyFields);
        onSaved?.(result);
      }
      return result;
    },
    initialActionState,
  );

  return (
    <form action={formAction} className={task ? "edit-form" : undefined} aria-label={task ? `Editar tarefa ${task.title}` : "Nova tarefa"} aria-busy={pending}>
      <fieldset disabled={pending}>
        {task && <legend>Editar tarefa</legend>}
        <label htmlFor={`${prefix}-title`}>Título <span className="required">*</span></label>
        <input ref={titleInput} id={`${prefix}-title`} name="title" required maxLength={200} placeholder="O que precisa ser feito?" value={fields.title} onChange={(event) => setFields({ ...fields, title: event.target.value })} />

        <div className="field-label">
          <label htmlFor={`${prefix}-description`}>Descrição <span className="optional">opcional</span></label>
          {task && <button className="text-link" type="button" disabled={!fields.description} onClick={() => setFields({ ...fields, description: "" })}>Limpar descrição</button>}
        </div>
        <textarea id={`${prefix}-description`} name="description" maxLength={5000} rows={3} placeholder="Adicione um pouco de contexto…" value={fields.description} onChange={(event) => setFields({ ...fields, description: event.target.value })} />

        <label htmlFor={`${prefix}-priority`}>Prioridade</label>
        <select id={`${prefix}-priority`} name="priority" value={fields.priority} onChange={(event) => setFields({ ...fields, priority: event.target.value })}>
          {Object.entries(taskPriorities).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>

        {task && <>
          <label htmlFor={`${prefix}-status`}>Status</label>
          <select id={`${prefix}-status`} name="status" value={fields.status} onChange={(event) => setFields({ ...fields, status: event.target.value })}>
            {Object.entries(taskStatuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </>}

        <div className="field-label">
          <label htmlFor={`${prefix}-due`}>Prazo <span className="optional">opcional</span></label>
          {task && <button className="text-link" type="button" disabled={!fields.due_local} onClick={() => setFields({ ...fields, due_local: "" })}>Limpar prazo</button>}
        </div>
        <input id={`${prefix}-due`} name="due_local" type="datetime-local" step="1" aria-describedby={`${prefix}-deadline-hint`} value={fields.due_local} onChange={(event) => setFields({ ...fields, due_local: event.target.value })} />
        <p id={`${prefix}-deadline-hint`} className="field-hint">Data e hora no fuso do seu dispositivo.</p>

        <div className={task ? "edit-actions" : undefined}>
          <button className="primary-button" type="submit">{pending ? "Salvando tarefa…" : task ? "Salvar alterações" : "Criar tarefa"}{!task && <span aria-hidden="true">+</span>}</button>
          {task && <button type="button" onClick={onCancel}>Cancelar edição</button>}
        </div>
      </fieldset>
      <ActionFeedback state={pending ? { status: "idle", message: "Salvando sua tarefa…" } : state} />
    </form>
  );
}
