import type { Task } from "@/lib/tasks";

export type WorkspaceEvent = {
  id: string;
  title: string;
  start: string;
  end: string;
  all_day: boolean;
  source: "calendar";
};

export type Message = {
  id: string;
  source: "gmail" | "chat";
  subject: string;
  sender: string;
  received_at: string;
  task_ids: string[];
  linked_tasks: { id: string; title: string }[];
};

export type Source = {
  id: "calendar" | "gmail" | "chat" | "openai";
  status: "demo" | "connected" | "disconnected" | "unavailable" | "planned";
  detail: string;
  can_connect?: boolean;
  can_disconnect?: boolean;
};

export type ChatChoices = {
  items: { name: string; label: string; selected: boolean }[];
  next_page_token: string | null;
  limit: number;
};

export type Reference = { kind: "task" | "event" | "message"; id: string; label: string };
export type Briefing = { text: string; references: Reference[]; gaps: string[] };
export type AssistantReply = Briefing & { mode: "rules" | "openai" };
export type Workspace = {
  demo: boolean;
  tasks: Task[];
  counts: { open: number; overdue: number };
  events: WorkspaceEvent[];
  messages: Message[];
  sources: Source[];
  briefing: Briefing;
};

export const sourceNames = {
  calendar: "Google Calendar", gmail: "Gmail", chat: "Google Chat", openai: "OpenAI",
} as const;

export function referenceHref(reference: Reference) {
  const id = encodeURIComponent(reference.id);
  if (reference.kind === "task") return `/tarefas/${id}`;
  return reference.kind === "event" ? `/agenda#evento-${id}` : `/mensagens#mensagem-${id}`;
}

export const workspaceZone = "America/Sao_Paulo";

export function formatDate(value: string | Date, options: Intl.DateTimeFormatOptions, zone = workspaceZone) {
  const date = typeof value === "string" ? new Date(value) : value;
  return new Intl.DateTimeFormat("pt-BR", { ...options, timeZone: zone }).format(date);
}
