// A stand-in for the backend in component tests: each test lists the routes it needs, as
// "METHOD /path" → a handler, and gets back the requests the page made. Unlisted routes fail
// loudly, so a test can't pass on a request it didn't expect.
import { vi } from "vitest";

export type Reply = { status?: number; body?: unknown };
type Handler = (request: { body: unknown; url: URL }) => Reply | Promise<Reply>;
export type Routes = Record<string, Handler | Reply>;
export type Call = { method: string; path: string; body: unknown };

export function apiError(status: number, code: string, message = code): Reply {
  return { status, body: { error: { code, message, trace_id: null } } };
}

export function mockApi(routes: Routes): Call[] {
  const calls: Call[] = [];
  vi.stubGlobal("fetch", async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input), "http://localhost");
    const method = (init?.method ?? "GET").toUpperCase();
    const path = url.pathname.replace(/^\/api/, "");
    const body = typeof init?.body === "string" ? JSON.parse(init.body) : (init?.body ?? null);
    calls.push({ method, path, body });
    const route = routes[`${method} ${path}`];
    if (route === undefined) throw new Error(`No mock for ${method} ${path}`);
    const reply = typeof route === "function" ? await route({ body, url }) : route;
    const status = reply.status ?? 200;
    return new Response(status === 204 ? null : JSON.stringify(reply.body ?? null), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
  return calls;
}
