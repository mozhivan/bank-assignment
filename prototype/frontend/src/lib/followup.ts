// Post-Meeting Follow-up (US-4): Customers and Contacts, sample notes, starting a run, the Drafts
// it produces, the RM's decision, and the outbox. Drafts stay in the assistant's store until
// the owning RM approves them (FR-040, ADR-0002).
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, postJson } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";

export type CustomerSummary = Schemas["CustomerSummary"];
export type Contact = Schemas["ContactRecord"];
export type CustomerProfile = Schemas["CustomerProfile"];
export type Sample = Schemas["Sample"];

export type SalesOpportunity = Schemas["SalesOpportunity"];
export type CallReportPayload = Schemas["CallReportPayload"];
export type TaskPayload = Schemas["TaskPayload"];
export type EmailPayload = Schemas["FollowUpEmail"];
export type Draft = Schemas["Batch"]["drafts"][number];
export type DraftStatus = Schemas["BatchSummary"]["status"];
/** `can_decide`: only the owning RM may approve or reject (FR-005, AS-4.8). */
export type BatchSummary = Schemas["BatchSummary"];
export type Batch = Schemas["Batch"];
export type OutboxEmail = Schemas["OutboxEmail"];

export type Edit = { draft_id: string; changes: Record<string, unknown> };

export function useCustomers() {
  return useQuery({ queryKey: ["customers"], queryFn: () => api<CustomerSummary[]>("/customers") });
}

export function useCustomer(id: string | null) {
  return useQuery({ queryKey: ["customer", id], queryFn: () => api<CustomerProfile>(`/customers/${id}`), enabled: id !== null });
}

export function useSamples() {
  return useQuery({ queryKey: ["followup-samples"], queryFn: () => api<Schemas["Samples"]>("/followup/samples"), staleTime: Infinity });
}

export function useStartFollowUp() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: Schemas["FollowUpStart"]) =>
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
      return api<Schemas["UploadedNotes"]>("/followup/upload", { method: "POST", body: form });
    },
  });
}

export function useBatch(batchId: string) {
  return useQuery({ queryKey: ["batch", batchId], queryFn: () => api<Batch>(`/drafts/${batchId}`) });
}

export function useBatches(status: DraftStatus, rmId: string | null) {
  const query = new URLSearchParams({ status, ...(rmId ? { rm_id: rmId } : {}) });
  return useQuery({ queryKey: ["batches", status, rmId], queryFn: () => api<Schemas["Batches"]>(`/drafts?${query}`) });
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
    queryFn: () => api<Schemas["Outbox"]>(rmId ? `/outbox?rm_id=${encodeURIComponent(rmId)}` : "/outbox"),
  });
}
