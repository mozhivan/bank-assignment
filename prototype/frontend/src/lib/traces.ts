// Reasoning traces (US-5, FR-060) from GET /api/traces/{trace_id}; steps as plan §5.9 records them.
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";

export type StepKind = "input" | "guardrail" | "retrieval" | "tool" | "model" | "rule" | "output";

export type RetrievedPassage = {
  passage_id: string;
  doc_id: string;
  version: string;
  section_path: string;
  score: number;
  cosine?: number;
  fts_rank?: number | null;
  vector_rank?: number | null;
};

export type TraceStep = {
  seq: number;
  kind: StepKind;
  name: string;
  detail: Record<string, unknown> & {
    customer_id?: string;
    provider?: string;
    passages?: RetrievedPassage[];
    excluded?: Record<string, number>;
  };
  passed: boolean | null;
  duration_ms: number;
  input_summary: string | null;
  output_summary: string | null;
};

/** The API types a step only as an object; its shape by kind is the frontend's reading of it. */
export type Trace = Omit<Schemas["TraceView"], "steps"> & { steps: TraceStep[] };

export function useTrace(traceId: string | null) {
  return useQuery({
    queryKey: ["trace", traceId],
    queryFn: () => api<Trace>(`/traces/${encodeURIComponent(traceId!)}`),
    enabled: traceId !== null,
    staleTime: Infinity, // a saved trace never changes
  });
}
