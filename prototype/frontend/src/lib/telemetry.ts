/** Telemetry UI (plan §8, §5.9): the Aspire Dashboard, published by Compose on the host. */
export const TELEMETRY_URL = "http://localhost:18888";

/** The same request as a distributed trace in the dashboard (AS-5.2). The trace ID is the
 *  OpenTelemetry trace ID of the request's root span, so it is the same in both places. */
export const telemetryTraceUrl = (traceId: string): string => `${TELEMETRY_URL}/traces/detail/${traceId}`;
