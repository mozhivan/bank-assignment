// Post-Meeting Follow-up (US-4): Customers and Contacts, sample notes, starting a run, the Drafts
// it produces, the RM's decision, and the outbox. Drafts stay in the assistant's store until
// the owning RM approves them (FR-040, ADR-0002).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, postJson } from "@/lib/api";

export type CustomerSummary = { id: string; code: string; trade_name: string; rm_id: string };
export type Contact = { id: string; name: string; role: string; email: string; phone: string };
export type CustomerProfile = CustomerSummary & { sector: string; contacts: Contact[] };
export type Sample = { id: string; title: string; profile: string; notes: string };

export type SalesOpportunity = { product: string | null; doc_id: string | null; description: string; product_hint?: string };
export type CallReportPayload = {
  summary: string;
  customer_needs: string[];
  sales_opportunities: SalesOpportunity[];
  risks: string[];
  meeting_date: string;
  contact_ids: string[];
};
export type TaskPayload = {
  description: string;
  due_date: string;
  due_text: string | null;
  due_date_from_notes: boolean;
  owner_id: string;
  owner_name: string;
  position: number;
};
export type EmailPayload = { to_contact_id: string; to_name: string; to_email: string; subject: string; body: string };

type DraftBase = { id: string; status: DraftStatus; decided_at: string | null; decided_by: string | null };
export type Draft =
  | (DraftBase & { kind: "call_report"; payload: CallReportPayload })
  | (DraftBase & { kind: "task"; payload: TaskPayload })
  | (DraftBase & { kind: "email"; payload: EmailPayload });

export type DraftStatus = "pending" | "approved" | "rejected";

export type BatchSummary = {
  batch_id: string;
  status: DraftStatus;
  owner_id: string;
  customer: { id: string; code: string; trade_name: string };
  trace_id: string | null;
  created_at: string;
  /** Only the owning RM may approve or reject (FR-005, AS-4.8). */
  can_decide: boolean;
};
export type Batch = BatchSummary & { drafts: Draft[] };

export type OutboxEmail = {
  id: string;
  batch_id: string;
  rm_id: string;
  customer_id: string;
  to_name: string;
  to_email: string;
  subject: string;
  body: string;
  approved_at: string;
};

export type Edit = { draft_id: string; changes: Record<string, unknown> };

export function useCustomers() {
  return useQuery({ queryKey: ["customers"], queryFn: () => api<CustomerSummary[]>("/customers") });
}

export function useCustomer(id: string | null) {
  return useQuery({ queryKey: ["customer", id], queryFn: () => api<CustomerProfile>(`/customers/${id}`), enabled: id !== null });
}

export function useSamples() {
  return useQuery({ queryKey: ["followup-samples"], queryFn: () => api<{ samples: Sample[] }>("/followup/samples"), staleTime: Infinity });
}

export function useStartFollowUp() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: { customer_id: string; contact_ids: string[]; meeting_date: string; notes: string }) =>
      postJson<Batch>("/followup", request),
    onSuccess: (batch) => {
      queryClient.setQueryData(["batch", batch.batch_id], batch);
      void queryClient.invalidateQueries({ queryKey: ["batches"] });
    },
  });
}

/** A .txt or .vtt transcript → its text, for the RM to check before submitting (FR-031). */
export function useUploadNotes() {
  return useMutation({
    mutationFn: (file: File) => {
      const form = new FormData();
      form.append("file", file);
      return api<{ filename: string; format: string; notes: string }>("/followup/upload", { method: "POST", body: form });
    },
  });
}

export function useBatch(batchId: string) {
  return useQuery({ queryKey: ["batch", batchId], queryFn: () => api<Batch>(`/drafts/${batchId}`) });
}

export function useBatches(status: DraftStatus, rmId: string | null) {
  const query = new URLSearchParams({ status, ...(rmId ? { rm_id: rmId } : {}) });
  return useQuery({ queryKey: ["batches", status, rmId], queryFn: () => api<{ batches: BatchSummary[] }>(`/drafts?${query}`) });
}

/** Approve (with the RM's edits) or reject; the answer is the batch as decided. */
export function useDecide(batchId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (decision: { approve: true; edits: Edit[] } | { approve: false }) =>
      decision.approve
        ? postJson<Batch>(`/drafts/${batchId}/approve`, { edits: decision.edits })
        : postJson<Batch>(`/drafts/${batchId}/reject`),
    onSuccess: (batch) => {
      queryClient.setQueryData(["batch", batchId], batch);
      void queryClient.invalidateQueries({ queryKey: ["batches"] });
      void queryClient.invalidateQueries({ queryKey: ["outbox"] });
    },
  });
}

export function useOutbox(rmId: string | null) {
  return useQuery({
    queryKey: ["outbox", rmId],
    queryFn: () => api<{ emails: OutboxEmail[] }>(rmId ? `/outbox?rm_id=${encodeURIComponent(rmId)}` : "/outbox"),
  });
}
