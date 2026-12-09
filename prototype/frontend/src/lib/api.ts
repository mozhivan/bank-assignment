// Typed fetch over the backend's one error shape: {error: {code, message, trace_id}} (plan §7).

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly traceId: string | null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

type SessionEnded = (code: string) => void;
let onSessionEnded: SessionEnded | null = null;

/** Called when any request outside /auth/ answers 401: the session expired or was never there. */
export function setSessionEndedHandler(handler: SessionEnded | null): void {
  onSessionEnded = handler;
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    credentials: "same-origin",
    // JSON bodies are strings; a FormData upload sets its own multipart type.
    headers: { Accept: "application/json", ...(typeof init?.body === "string" ? { "Content-Type": "application/json" } : {}) },
    ...init,
  });
  if (!response.ok) throw await failureOf(response, path);
  return (response.status === 204 ? undefined : await response.json()) as T;
}

/** The ApiError for a failed response, after telling the app if it means the session is gone. */
export async function failureOf(response: Response, path: string): Promise<ApiError> {
  const body = await response.json().catch(() => null);
  const error = body?.error ?? {};
  const failure = new ApiError(response.status, error.code ?? "error", error.message ?? response.statusText, error.trace_id ?? null);
  if (failure.status === 401 && !path.startsWith("/auth/")) onSessionEnded?.(failure.code);
  return failure;
}

export function postJson<T>(path: string, body?: unknown): Promise<T> {
  return api<T>(path, { method: "POST", body: body === undefined ? undefined : JSON.stringify(body) });
}
