// The Knowledge Base (US-6): Reference Documents and ingestion runs, from /api/kb/*.
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

/** For an RM, a Restricted Document comes with its title and access level only (AS-6.2). */
export type KbDocument = {
  doc_id: string;
  title: string;
  access_level: "standard" | "restricted";
  viewable: boolean;
  type: string | null;
  format: string | null;
  version: string | null;
  effective_date: string | null;
  status: "effective" | "superseded" | null;
  owner_dept: string | null;
  passage_count: number | null;
};

export type IngestionRun = {
  id: string;
  started_at: string;
  finished_at: string | null;
  duration_s: number | null;
  added: number;
  changed: number;
  unchanged: number;
  failed: number;
  quarantined: number;
  failures: { source_path: string; reason: string | null }[];
};

export function useDocuments() {
  return useQuery({ queryKey: ["kb-documents"], queryFn: () => api<{ documents: KbDocument[] }>("/kb/documents") });
}

export function useIngestionRuns() {
  return useQuery({ queryKey: ["kb-runs"], queryFn: () => api<{ runs: IngestionRun[] }>("/kb/ingestion-runs") });
}
