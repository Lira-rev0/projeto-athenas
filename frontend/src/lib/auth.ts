import "server-only";

import { redirect } from "next/navigation";

import { backendRequest, hasSessionCookie } from "@/lib/backend";

type Profile = { id: string; email: string; display_name: string | null };

export async function sessionProfile(): Promise<Profile | "unavailable" | null> {
  if (!(await hasSessionCookie())) return null;
  try {
    const response = await backendRequest("/auth/session");
    if (response.status === 401) return null;
    return response.ok ? ((await response.json()) as Profile) : "unavailable";
  } catch {
    return "unavailable";
  }
}

export async function requireSession(): Promise<Profile> {
  const profile = await sessionProfile();
  if (profile === "unavailable") redirect("/login?erro=servico");
  if (!profile) redirect((await hasSessionCookie()) ? "/login?erro=sessao" : "/login");
  return profile;
}

export async function googleAvailable(): Promise<boolean | null> {
  try {
    const response = await backendRequest("/auth/status");
    if (!response.ok) return null;
    const body = (await response.json()) as { google_configured: boolean };
    return body.google_configured === true;
  } catch {
    return null;
  }
}
