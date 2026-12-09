// The Daily Digest (US-2) from GET /api/digest; a Team Lead names the RM (AS-1.4, FR-015).
import { useQuery } from "@tanstack/react-query";

import { api } from "@/lib/api";

export type Severity = "High" | "Medium" | "Low";
export type AlertType =
  | "Overdraft Limit Breach"
  | "KYC Review Due"
  | "Facility Expiry"
  | "Unusual Payment"
  | "Customer News";

export type DigestAlert = {
  alert_type: AlertType;
  severity: Severity;
  rule: string;
  figures: Record<string, string | number>;
  urgency: string;
  score: number;
  severity_weight: number;
  urgency_factor: number;
  exposure_factor: number;
};

export type DigestEntry = {
  customer: { id: string; code: string; trade_name: string };
  exposure_aed: number;
  priority_score: number;
  alerts: DigestAlert[];
  reason: string | null;
  talking_points: string[];
  narrative_blocked: boolean;
  trace_id: string;
};

export type Digest = {
  rm: { id: string; display_name: string };
  as_of: string;
  built_at: string;
  trace_id: string;
  entries: DigestEntry[];
  no_action_count: number;
  portfolio_count: number;
  cached: boolean;
};

export function useDigest(rmId: string | null, enabled = true) {
  return useQuery({
    queryKey: ["digest", rmId],
    queryFn: () => api<Digest>(rmId ? `/digest?rm_id=${encodeURIComponent(rmId)}` : "/digest"),
    enabled,
  });
}
