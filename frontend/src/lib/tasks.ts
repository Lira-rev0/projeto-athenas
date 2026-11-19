export const taskStatuses = {
  pendente: "Pendente",
  em_andamento: "Em andamento",
  concluida: "Concluída",
  cancelada: "Cancelada",
} as const;

export const taskPriorities = {
  baixa: "Baixa",
  media: "Média",
  alta: "Alta",
  urgente: "Urgente",
} as const;

export type TaskStatus = keyof typeof taskStatuses;
export type TaskPriority = keyof typeof taskPriorities;

export type Task = {
  id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority;
  due_at: string | null;
  created_at: string;
  updated_at: string;
};

export type TaskPage = {
  items: Task[];
  total: number;
  page: number;
  page_size: number;
};

export type TaskQuery = {
  page: number;
  page_size: number;
  status?: TaskStatus;
  priority?: TaskPriority;
};

export function taskQueryParams(query: TaskQuery): URLSearchParams {
  const params = new URLSearchParams();
  if (query.status) params.set("status", query.status);
  if (query.priority) params.set("priority", query.priority);
  params.set("page", String(query.page));
  params.set("page_size", String(query.page_size));
  return params;
}

export function taskListHref(query: TaskQuery): string {
  return `/?${taskQueryParams(query)}`;
}

export type TaskActionState = {
  status: "idle" | "success" | "error";
  message: string;
};

export const initialActionState: TaskActionState = { status: "idle", message: "" };
