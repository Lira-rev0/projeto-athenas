import "server-only";

import { redirect } from "next/navigation";
import { backendRequest } from "@/lib/backend";
import type { Workspace } from "@/lib/workspace";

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
