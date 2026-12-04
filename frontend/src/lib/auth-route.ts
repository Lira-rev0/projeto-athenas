import "server-only";

import { backendRequest } from "@/lib/backend";

const policies = { "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" };

export async function proxyAuth(
  path: "/auth/google" | "/auth/google/callback" | "/auth/logout" | "/auth/demo",
  request: Request,
): Promise<Response> {
  const query = new URLSearchParams();
  if (path === "/auth/google/callback") {
    const incoming = new URL(request.url).searchParams;
    for (const name of ["code", "state", "error"]) {
      for (const value of incoming.getAll(name)) query.append(name, value);
    }
  }

  try {
    const upstream = await backendRequest(query.size ? `${path}?${query}` : path, {
      method: request.method,
    });
    if (upstream.status === 403) {
      return new Response("Origem da requisição inválida.", { status: 403, headers: policies });
    }
    if (path === "/auth/demo" && (upstream.status === 404 || upstream.status === 429)) {
      return new Response(null, {
        status: 303,
        headers: { ...policies, Location: upstream.status === 429 ? "/login?erro=lotado" : "/login?erro=configuracao" },
      });
    }
    // The internal auth API generates the destination and cookie attributes.
    // Keep each Set-Cookie separate, including the callback's deletion cookie.
    const location = upstream.headers.get("location");
    if (upstream.status === 303 && location) {
      const destination = path === "/auth/google/callback" && location === "/" ? "/hoje" : location;
      const response = new Response(null, {
        status: 303,
        headers: { ...policies, Location: destination },
      });
      for (const cookie of upstream.headers.getSetCookie()) response.headers.append("Set-Cookie", cookie);
      return response;
    }
  } catch {
    // Use the same recovery path for timeouts and API failures.
  }

  return new Response(null, {
    status: 303,
    headers: { ...policies, Location: path === "/auth/logout" ? "/?erro=saida" : "/login?erro=servico" },
  });
}
