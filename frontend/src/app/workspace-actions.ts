"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { requireSession } from "@/lib/auth";
import { backendRequest } from "@/lib/backend";
import type { TaskActionState } from "@/lib/tasks";
import type { AssistantReply } from "@/lib/workspace";

const uuid = /^[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}$/i;
export type QuestionState = { error?: string; reply?: AssistantReply; question?: string };

export async function changeChatSelection(_previous: TaskActionState, form: FormData): Promise<TaskActionState> {
  await requireSession();
  const name = String(form.get("space_name") ?? "");
  const operation = form.get("operation");
  if (!/^spaces\/[A-Za-z0-9_-]{1,128}$/.test(name) || !["include", "exclude"].includes(String(operation))) {
    return { status: "error", message: "Selecione uma conversa válida." };
  }
  let response: Response;
  try {
    response = await backendRequest(`/integrations/chat/spaces/${name.split("/")[1]}`, {
      method: operation === "include" ? "PUT" : "DELETE",
    });
  } catch {
    return { status: "error", message: "Não foi possível confirmar a seleção. Atualize a página." };
  }
  if (response.status === 401) redirect("/login?erro=sessao");
  if (!response.ok) return { status: "error", message: response.status === 422
    ? "Selecione no máximo cinco conversas." : "Não foi possível alterar a seleção. Confira sua conexão com o Google Chat." };
  revalidatePath("/integracoes");
  revalidatePath("/mensagens");
  revalidatePath("/hoje");
  revalidatePath("/briefing");
  return { status: "success", message: operation === "include" ? "Conversa incluída." : "Conversa removida e vínculos locais apagados." };
}

export async function changeMessageLink(_previous: TaskActionState, form: FormData): Promise<TaskActionState> {
  await requireSession();
  const messageId = String(form.get("message_id") ?? "");
  const taskId = String(form.get("task_id") ?? "");
  const operation = form.get("operation");
  if (!uuid.test(messageId) || !uuid.test(taskId) || (operation !== "link" && operation !== "unlink")) {
    return { status: "error", message: "Selecione uma tarefa válida." };
  }
  let response: Response;
  try {
    response = await backendRequest(`/workspace/messages/${messageId}/tasks/${taskId}`, {
      method: operation === "link" ? "PUT" : "DELETE",
    });
  } catch {
    return { status: "error", message: "Não foi possível confirmar o vínculo. Atualize a página." };
  }
  if (response.status === 401) redirect("/login?erro=sessao");
  if (!response.ok) return {
    status: "error",
    message: response.status === 404 ? "A mensagem ou a tarefa já não está disponível." : "Não foi possível atualizar este vínculo.",
  };
  revalidatePath("/mensagens");
  return { status: "success", message: operation === "link" ? "Tarefa associada." : "Vínculo removido." };
}

export async function askWorkspace(_previous: QuestionState, form: FormData): Promise<QuestionState> {
  const user = await requireSession();
  const question = String(form.get("question") ?? "").trim();
  if (!question || question.length > 500) return { error: "Escreva uma pergunta de até 500 caracteres." };
  let response: Response;
  try {
    response = await backendRequest("/workspace/assistant", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, use_openai: !user.demo && form.get("use_openai") === "on" }),
      signal: AbortSignal.timeout(35_000),
    });
  } catch {
    return { error: "O assistente demorou a responder. Consulte o briefing ou tente novamente." };
  }
  if (response.status === 401) redirect("/login?erro=sessao");
  if (!response.ok) return { error: response.status === 429
    ? "Limite de consultas atingido. Aguarde antes de tentar novamente."
    : "O assistente não pôde concluir a consulta. O briefing continua disponível." };
  return { question, reply: await response.json() as AssistantReply };
}
