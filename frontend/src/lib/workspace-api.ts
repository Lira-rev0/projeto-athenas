import "server-only";

import { redirect } from "next/navigation";
import { backendRequest } from "@/lib/backend";
import type { ChatChoices, Workspace } from "@/lib/workspace";

export async function readWorkspace(): Promise<Workspace | null> {
  let response: Response;
  try {
    response = await backendRequest("/workspace", { signal: AbortSignal.timeout(32_000) });
  } catch {
    return null;
  }
  if (response.status === 401) redirect("/login?erro=sessao");
  return response.ok ? response.json() : null;
}

export async function readChatChoices(pageToken: string): Promise<ChatChoices | null> {
  try {
    const response = await backendRequest(`/integrations/chat/spaces?${new URLSearchParams({page_token: pageToken})}`, {
      signal: AbortSignal.timeout(20_000),
    });
    if (response.ok) return await response.json();
  } catch {
    // The rest of the workspace remains usable when Chat is unavailable.
  }
  return null;
}
