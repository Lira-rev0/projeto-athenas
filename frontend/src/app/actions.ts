"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";

import { requireSession } from "@/lib/auth";
import { taskRequest } from "@/lib/task-api";
import { taskPriorities, taskStatuses, type TaskActionState } from "@/lib/tasks";

function failure(message: string): TaskActionState {
  return { status: "error", message };
}

function responseError(status: number, fallback: string): TaskActionState {
  if (status === 401) redirect("/login?erro=sessao");
  if (status === 403) return failure("Atualize a página e tente novamente.");
  if (status === 404) return failure("Esta tarefa não existe mais. Atualize a lista.");
  if (status === 422) return failure("Confira os campos informados e tente novamente.");
  return failure(fallback);
}

function readTaskFields(formData: FormData): {
  fields: Record<string, string | null>;
  error?: string;
} {
  const fields: Record<string, string | null> = {};
  for (const name of ["title", "description", "priority", "status", "due_at"]) {
    if (formData.has(name)) {
      const value = String(formData.get(name) ?? "").trim();
      fields[name] = !value && (name === "description" || name === "due_at") ? null : value;
    }
  }

  if ("title" in fields && (!fields.title || fields.title.length > 200)) {
    return { fields, error: "Informe um título entre 1 e 200 caracteres, além de espaços." };
  }
  if (fields.description && fields.description.length > 5000) {
    return { fields, error: "A descrição deve ter no máximo 5.000 caracteres." };
  }
  if ("priority" in fields && !Object.hasOwn(taskPriorities, fields.priority ?? "")) {
    return { fields, error: "Selecione uma prioridade válida." };
  }
  if ("status" in fields && !Object.hasOwn(taskStatuses, fields.status ?? "")) {
    return { fields, error: "Selecione um status válido." };
  }
  const dueAt = fields.due_at;
  if (dueAt && (!/^\d{4}-\d{2}-\d{2}T.+(?:Z|[+-]\d{2}:\d{2})$/.test(dueAt) || Number.isNaN(Date.parse(dueAt)))) {
    return { fields, error: "Informe um prazo válido, com fuso horário." };
  }
  return { fields };
}

export async function createTask(
  _previous: TaskActionState,
  formData: FormData,
): Promise<TaskActionState> {
  await requireSession();
  const { fields, error } = readTaskFields(formData);
  if (error) return failure(error);
  if (!fields.title) {
    return failure("Informe um título entre 1 e 200 caracteres, além de espaços.");
  }

  let response: Response;
  try {
    response = await taskRequest("", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(fields),
    });
  } catch {
    return failure("Não foi possível confirmar a criação. Atualize a lista antes de tentar novamente.");
  }
  if (!response.ok) {
    return responseError(response.status, "Não foi possível criar a tarefa. Tente novamente.");
  }

  revalidatePath("/");
  return { status: "success", message: "Tarefa criada com sucesso." };
}

export async function updateTask(
  _previous: TaskActionState,
  formData: FormData,
): Promise<TaskActionState> {
  await requireSession();
  const id = String(formData.get("task_id") ?? "");
  const operation = String(formData.get("operation") ?? "");

  if (!/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id)) {
    return failure("Não foi possível identificar a tarefa. Atualize a lista.");
  }
  if (!["delete", "status", "edit"].includes(operation)) return failure("Ação inválida.");
  const { fields, error } = readTaskFields(formData);
  if (operation !== "delete" && error) return failure(error);
  if (operation === "status" && !fields.status) return failure("Selecione um status válido.");
  if (operation === "edit" && Object.keys(fields).length === 0) {
    return { status: "success", message: "Nenhuma alteração para salvar." };
  }

  let response: Response;
  try {
    response = await taskRequest(`/${id}`, {
      method: operation === "delete" ? "DELETE" : "PATCH",
      ...(operation !== "delete" && {
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(operation === "status" ? { status: fields.status } : fields),
      }),
    });
  } catch {
    return failure("Não foi possível confirmar a alteração. Atualize a lista e tente novamente.");
  }
  if (!response.ok) {
    return responseError(
      response.status,
      operation === "delete"
        ? "Não foi possível excluir a tarefa. Tente novamente."
        : "Não foi possível atualizar a tarefa. Tente novamente.",
    );
  }

  revalidatePath("/");
  return {
    status: "success",
    message: operation === "delete" ? "Tarefa excluída." : operation === "edit" ? "Tarefa atualizada." : "Status atualizado.",
  };
}
