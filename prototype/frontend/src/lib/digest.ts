// The Daily Digest (US-2) from GET /api/digest; a Team Lead names the RM (AS-1.4, FR-015).
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";

export type Severity = Schemas["Severity"];
export type AlertType = Schemas["AlertType"];
export type DigestAlert = Schemas["DigestAlert"];
export type DigestEntry = Schemas["DigestEntry"];
export type Digest = Schemas["Digest"];

export function useDigest(rmId: string | null, enabled = true) {
  return useQuery({
    queryKey: ["digest", rmId],
    queryFn: () => api<Digest>(rmId ? `/digest?rm_id=${encodeURIComponent(rmId)}` : "/digest"),
    enabled,
  });
}
