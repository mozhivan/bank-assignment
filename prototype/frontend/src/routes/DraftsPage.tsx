import { useTranslation } from "react-i18next";
import { Link, useSearchParams } from "react-router";

import { DraftStatusBadge } from "@/components/followup/DraftStatusBadge";
import { RmPicker, useChosenRm } from "@/components/RmPicker";

import { useCurrentUser } from "@/lib/auth";
import { useBatches, type DraftStatus } from "@/lib/followup";
import { formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";

const STATUSES: DraftStatus[] = ["pending", "approved", "rejected"];

/** Batches of Drafts: an RM's own, or a Team Lead's team's, read-only (AS-4.6, AS-4.8). */
export function DraftsPage() {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const [params, setParams] = useSearchParams();
  const status = (STATUSES.find((s) => s === params.get("status")) ?? "pending") as DraftStatus;
  const isLead = me.user.role === "team_lead";
  const batches = useBatches(status, useChosenRm());
  const ownerName = (id: string) => (id === me.user.id ? me.user.display_name : (me.team_members.find((m) => m.id === id)?.display_name ?? ""));
  const choose = (change: Record<string, string>) => setParams({ ...Object.fromEntries(params), ...change }, { replace: true });

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.drafts")}</h1>
        <div role="group" aria-label={t("drafts.filter")} className="flex flex-wrap gap-1">
          {STATUSES.map((s) => (
            <button
              key={s}
              type="button"
              aria-pressed={s === status}
              onClick={() => choose({ status: s })}
              className={cn("rounded-md border px-3 py-1 text-sm max-md:min-h-10", s === status ? "border-primary bg-primary/10 text-primary" : "text-muted-foreground")}
            >
              {t(`drafts.status.${s}`)}
            </button>
          ))}
        </div>
        <RmPicker label={t("drafts.rm")} />
      </div>

      {batches.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
      {batches.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {batches.data && batches.data.batches.length === 0 && <p className="text-muted-foreground">{t(`drafts.empty.${status}`)}</p>}
      {batches.data && batches.data.batches.length > 0 && (
        <ul className="divide-y rounded-lg border bg-background" aria-label={t(`drafts.list.${status}`)}>
          {batches.data.batches.map((b) => (
            <li key={b.batch_id} className="relative flex flex-wrap items-center gap-x-3 gap-y-1 px-4 py-3 hover:bg-muted/40">
              {/* The link covers the whole row, so the row is one big tap target. */}
              <Link to={`/drafts/${b.batch_id}`} className="font-medium text-primary after:absolute after:inset-0 hover:underline" dir="ltr">
                {b.customer.trade_name}
              </Link>
              <span className="text-xs text-muted-foreground" dir="ltr">{b.customer.code}</span>
              {isLead && <span className="text-sm text-muted-foreground">{ownerName(b.owner_id)}</span>}
              <span className="ms-auto text-sm text-muted-foreground">{formatDateTime(b.created_at)}</span>
              <DraftStatusBadge status={b.status} />
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
