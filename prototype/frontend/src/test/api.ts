// A stand-in for the backend in component tests: each test lists the routes it needs, as
// "METHOD /path" → a handler, and gets back the requests the page made. Unlisted routes fail
// loudly, so a test can't pass on a request it didn't expect.
import { vi } from "vitest";

/** `stream` answers as server-sent events, one chunk at a time (`sse()` builds one). */
export type Reply = { status?: number; body?: unknown; stream?: ReadableStream<Uint8Array> };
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
    if (reply.stream) return new Response(reply.stream, { status, headers: { "Content-Type": "text/event-stream" } });
    return new Response(status === 204 ? null : JSON.stringify(reply.body ?? null), {
      status,
      headers: { "Content-Type": "application/json" },
    });
  });
  return calls;
}

export type SseEvent = [event: string, data: unknown];

const frame = ([event, data]: SseEvent) => new TextEncoder().encode(`event: ${event}\ndata: ${JSON.stringify(data)}\n\n`);

/** A finished stream of events, split mid-frame too, as a network can deliver it. */
export function sse(events: SseEvent[]): ReadableStream<Uint8Array> {
  const bytes = events.map(frame);
  return new ReadableStream({
    start(controller) {
      for (const chunk of bytes) {
        const cut = Math.floor(chunk.length / 2);
        controller.enqueue(chunk.slice(0, cut));
        controller.enqueue(chunk.slice(cut));
      }
      controller.close();
    },
  });
}

/** A stream the test feeds by hand, to see what the page shows before it ends. */
export function manualSse() {
  let controller!: ReadableStreamDefaultController<Uint8Array>;
  const stream = new ReadableStream<Uint8Array>({ start: (c) => void (controller = c) });
  return { stream, send: (...events: SseEvent[]) => events.forEach((e) => controller.enqueue(frame(e))), end: () => controller.close() };
}

/** The events the Q&A stream sends for an answer: tokens a word at a time, then the rest. */
export function answerEvents(text: string, rest: SseEvent[]): SseEvent[] {
  return [...text.split(/(?<= )/).map((word): SseEvent => ["token", { text: word }]), ...rest];
}
