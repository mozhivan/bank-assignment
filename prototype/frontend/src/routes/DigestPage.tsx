import { useState } from "react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";

import { DigestEntryCard } from "@/components/digest/DigestEntryCard";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { useCurrentUser } from "@/lib/auth";
import { useDigest } from "@/lib/digest";
import { formatDate } from "@/lib/format";

/** The Daily Digest (US-2). A Team Lead picks which RM's Digest to read (AS-1.4); the choice
 *  is in the address, so it survives a reload. */
export function DigestPage() {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const [params, setParams] = useSearchParams();
  const isLead = me.user.role === "team_lead";
  const team = me.team_members;
  const rmId = isLead ? (team.find((m) => m.id === params.get("rm"))?.id ?? team[0]?.id ?? null) : null;
  const digest = useDigest(rmId, !isLead || rmId !== null);
  const [trace, setTrace] = useState<{ traceId: string; customerId: string } | null>(null);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.digest")}</h1>
          {digest.data && <p className="text-sm text-muted-foreground">{formatDate(digest.data.as_of)}</p>}
        </div>
        {isLead && team.length > 0 && (
          <label className="ms-auto flex items-center gap-2 text-sm">
            {t("digest.showingFor")}
            <select
              className="h-9 rounded-md border bg-background px-2"
              value={rmId ?? ""}
              onChange={(e) => setParams({ rm: e.target.value }, { replace: true })}
            >
              {team.map((member) => (
                <option key={member.id} value={member.id} translate="no">
                  {member.display_name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {digest.isPending && <p role="status" className="text-muted-foreground">{t("digest.loading")}</p>}
      {digest.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {digest.data && (
        <>
          <p className="rounded-md bg-muted px-3 py-2 text-sm">
            {t("digest.noAction", { count: digest.data.no_action_count, total: digest.data.portfolio_count })}
          </p>
          {digest.data.entries.length === 0 ? (
            <p className="text-muted-foreground">{t("digest.empty")}</p>
          ) : (
            <ol className="space-y-3" aria-label={t("digest.listLabel")}>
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
