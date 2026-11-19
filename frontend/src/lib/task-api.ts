import "server-only";

import { backendRequest } from "@/lib/backend";
import { taskQueryParams, type TaskPage, type TaskQuery } from "@/lib/tasks";

export function taskRequest(path = "", init?: RequestInit): Promise<Response> {
  return backendRequest(`/tasks${path}`, init);
}

export async function listTasks(query: TaskQuery): Promise<TaskPage | "authentication-required" | null> {
  try {
    const response = await taskRequest(`?${taskQueryParams(query)}`);
    if (response.status === 401) return "authentication-required";
    if (!response.ok) return null;
    return (await response.json()) as TaskPage;
  } catch {
    return null;
  }
}
