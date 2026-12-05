import { backendRequest } from "@/lib/backend";

type Context = { params: Promise<{ provider: string; operation: string }> };
const privateHeaders = { "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" };

function redirectTo(location: string) {
  return new Response(null, { status: 303, headers: { ...privateHeaders, Location: location } });
}

async function proxyConsent(request: Request, { params }: Context) {
  const { provider, operation } = await params;
  if (!["calendar", "gmail", "chat"].includes(provider) ||
    !(request.method === "GET" ? operation === "callback" : ["connect", "disconnect"].includes(operation))) {
    return new Response(null, { status: 404, headers: privateHeaders });
  }
  const parameters = new URLSearchParams();
  if (operation === "callback") {
    const incoming = new URL(request.url).searchParams;
    for (const field of ["state", "code", "error"]) {
      for (const value of incoming.getAll(field)) parameters.append(field, value);
    }
  }
  try {
    const path = `/integrations/${provider}/${operation}${parameters.size ? `?${parameters}` : ""}`;
    const response = await backendRequest(path, { method: request.method });
    if (response.status === 401) return redirectTo("/login?erro=sessao");
    if (response.status === 403) return new Response("Origem ou permissão inválida.", { status: 403, headers: privateHeaders });
    const location = response.headers.get("location");
    if (response.status === 303 && location) {
      if (location === "/integracoes" || /^\/integracoes\?resultado=[a-z-]+$/.test(location)) return redirectTo(location);
      if (operation === "connect") {
        const url = new URL(location);
        if (url.origin === "https://accounts.google.com" && url.pathname === "/o/oauth2/v2/auth") return redirectTo(url.href);
      }
    }
  } catch {
    // Never reflect provider errors or callback data in the browser.
  }
  return redirectTo("/integracoes?resultado=indisponivel");
}

export { proxyConsent as GET, proxyConsent as POST };
