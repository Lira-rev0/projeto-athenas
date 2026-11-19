import { proxyAuth } from "@/lib/auth-route";

export function POST(request: Request): Promise<Response> {
  return proxyAuth("/auth/google", request);
}
