import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";

import { useCurrentUser } from "@/lib/auth";
import { useBatches, type DraftStatus } from "@/lib/followup";
import { formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";
import { STATUS_STYLE } from "@/routes/DraftReviewPage";

const STATUSES: DraftStatus[] = ["pending", "approved", "rejected"];

/** Batches of Drafts: an RM's own, or a Team Lead's team's, read-only (AS-4.6, AS-4.8). */
export function DraftsPage() {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const [params, setParams] = useSearchParams();
  const status = (STATUSES.find((s) => s === params.get("status")) ?? "pending") as DraftStatus;
  const isLead = me.user.role === "team_lead";
  const rmId = isLead ? (me.team_members.find((m) => m.id === params.get("rm"))?.id ?? null) : null;
  const batches = useBatches(status, rmId);
  const ownerName = (id: string) => (id === me.user.id ? me.user.display_name : (me.team_members.find((m) => m.id === id)?.display_name ?? ""));
  const choose = (change: Record<string, string>) => setParams({ ...Object.fromEntries(params), ...change }, { replace: true });

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.drafts")}</h1>
        <div role="group" aria-label={t("drafts.filter")} className="flex gap-1">
          {STATUSES.map((s) => (
            <button
              key={s}
              type="button"
              aria-pressed={s === status}
              onClick={() => choose({ status: s })}
              className={cn("rounded-md border px-3 py-1 text-sm", s === status ? "border-primary bg-primary/10 text-primary" : "text-muted-foreground")}
            >
              {t(`drafts.status.${s}`)}
            </button>
          ))}
        </div>
        {isLead && (
          <label className="ms-auto flex items-center gap-2 text-sm">
            {t("drafts.rm")}
            <select className="h-9 rounded-md border bg-background px-2" value={rmId ?? ""} onChange={(e) => choose({ rm: e.target.value })}>
              <option value="">{t("drafts.wholeTeam")}</option>
              {me.team_members.map((m) => (
                <option key={m.id} value={m.id} translate="no">
                  {m.display_name}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>

      {batches.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
      {batches.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {batches.data && batches.data.batches.length === 0 && <p className="text-muted-foreground">{t(`drafts.empty.${status}`)}</p>}
      {batches.data && batches.data.batches.length > 0 && (
        <ul className="divide-y rounded-lg border bg-background" aria-label={t(`drafts.list.${status}`)}>
          {batches.data.batches.map((b) => (
            <li key={b.batch_id} className="flex flex-wrap items-center gap-3 px-4 py-3">
              <Link to={`/drafts/${b.batch_id}`} className="font-medium text-primary hover:underline" dir="ltr">
                {b.customer.trade_name}
              </Link>
              <span className="text-xs text-muted-foreground" dir="ltr">{b.customer.code}</span>
              {isLead && <span className="text-sm text-muted-foreground">{ownerName(b.owner_id)}</span>}
              <span className="ms-auto text-sm text-muted-foreground">{formatDateTime(b.created_at)}</span>
              <span className={cn("rounded-full border px-2 py-0.5 text-xs", STATUS_STYLE[b.status])}>{t(`drafts.status.${b.status}`)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
