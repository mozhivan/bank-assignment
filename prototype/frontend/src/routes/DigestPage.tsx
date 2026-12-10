import { CircleCheck } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { DigestEntryCard } from "@/components/digest/DigestEntryCard";
import { RmPicker, useChosenRm } from "@/components/RmPicker";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { useCurrentUser } from "@/lib/auth";
import { useDigest } from "@/lib/digest";
import { formatDate } from "@/lib/format";

/** The Daily Digest (US-2). A Team Lead picks which RM's Digest to read (AS-1.4). */
export function DigestPage() {
  const { t } = useTranslation();
  const rmId = useChosenRm({ required: true });
  const isLead = useCurrentUser().user.role === "team_lead";
  const digest = useDigest(rmId, !isLead || rmId !== null);
  const [trace, setTrace] = useState<{ traceId: string; customerId: string } | null>(null);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.digest")}</h1>
          {digest.data && <p className="text-sm text-muted-foreground">{formatDate(digest.data.as_of)}</p>}
        </div>
        <RmPicker label={t("digest.showingFor")} required />
      </div>

      {digest.isPending && <p role="status" className="text-muted-foreground">{t("digest.loading")}</p>}
      {digest.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {digest.data && (
        <>
          <p className="flex items-center gap-2 rounded-lg border bg-muted/50 px-3 py-2 text-sm">
            <CircleCheck className="size-4 shrink-0 text-emerald-700" aria-hidden="true" />
            {t("digest.noAction", { count: digest.data.no_action_count, total: digest.data.portfolio_count })}
          </p>
          {digest.data.entries.length === 0 ? (
            <p className="text-muted-foreground">{t("digest.empty")}</p>
          ) : (
            // Two columns from `lg`, filled row by row; the <ol> keeps rank order for the keyboard and
            // screen readers (AS-2.1), and cards keep their own height.
            <ol className="grid items-start gap-3 lg:grid-cols-2" aria-label={t("digest.listLabel")}>
              {digest.data.entries.map((entry, index) => (
                <li key={entry.customer.id}>
                  <DigestEntryCard
                    entry={entry}
                    rank={index + 1}
                    onShowTrace={(traceId) => setTrace({ traceId, customerId: entry.customer.id })}
                  />
                </li>
              ))}
            </ol>
          )}
        </>
      )}
      <TraceDrawer traceId={trace?.traceId ?? null} customerId={trace?.customerId} onClose={() => setTrace(null)} />
    </section>
  );
}
