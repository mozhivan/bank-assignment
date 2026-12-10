// The Knowledge Base (US-6): Reference Documents and ingestion runs, from /api/kb/*.
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";

/** Outside the reader's access levels, a document comes with its title and access level only. */
export type KbDocument = Schemas["KbDocument"];
export type IngestionRun = Schemas["IngestionRun"];

export function useDocuments() {
  return useQuery({ queryKey: ["kb-documents"], queryFn: () => api<Schemas["KbDocuments"]>("/kb/documents") });
}

export function useIngestionRuns() {
  return useQuery({ queryKey: ["kb-runs"], queryFn: () => api<Schemas["IngestionRuns"]>("/kb/ingestion-runs") });
}
