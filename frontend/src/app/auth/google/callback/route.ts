import { proxyAuth } from "@/lib/auth-route";

export function GET(request: Request): Promise<Response> {
  return proxyAuth("/auth/google/callback", request);
}
