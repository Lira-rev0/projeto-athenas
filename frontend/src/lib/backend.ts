import "server-only";

import { cookies, headers } from "next/headers";

const sessionCookies = ["__Host-athenas_session", "athenas_session"];
const authCookies = [...sessionCookies, "__Host-athenas_oauth", "athenas_oauth"];

export async function hasSessionCookie(): Promise<boolean> {
  const jar = await cookies();
  return sessionCookies.some((name) => jar.has(name));
}

export async function backendRequest(path: string, init: RequestInit = {}): Promise<Response> {
  const jar = await cookies();
  const forwarded = new Headers(init.headers);
  const cookieValues = authCookies.flatMap((name) => {
    const value = jar.get(name)?.value;
    return value && /^[A-Za-z0-9_-]{43}$/.test(value) ? [`${name}=${value}`] : [];
  });
  if (cookieValues.length) forwarded.set("Cookie", cookieValues.join("; "));

  if (init.method && init.method !== "GET") {
    const origin = (await headers()).get("origin");
    if (origin) forwarded.set("Origin", origin);
  }

  const baseUrl = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";
  return fetch(new URL(path, baseUrl), {
    ...init,
    headers: forwarded,
    cache: "no-store",
    redirect: "manual",
    signal: AbortSignal.timeout(12_000),
  });
}
