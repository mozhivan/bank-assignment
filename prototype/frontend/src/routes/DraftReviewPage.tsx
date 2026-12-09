import { CheckCircle2, ListTree, XCircle } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useParams } from "react-router";

import { DraftEditor, editsFrom } from "@/components/followup/DraftEditor";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api";
import { useCurrentUser } from "@/lib/auth";
import { useBatch, useCustomer, useDecide, type DraftStatus } from "@/lib/followup";
import { formatDateTime } from "@/lib/format";
import { cn } from "@/lib/utils";

export const STATUS_STYLE: Record<DraftStatus, string> = {
  pending: "bg-amber-50 text-amber-900 border-amber-300",
  approved: "bg-emerald-50 text-emerald-800 border-emerald-300",
  rejected: "bg-slate-100 text-slate-700 border-slate-300",
};

/** One batch of Drafts, awaiting the owning RM's decision (AS-4.4 to AS-4.6, AS-4.8). */
export function DraftReviewPage() {
  const { batchId = "" } = useParams();
  const { t } = useTranslation();
  const me = useCurrentUser();
  const batch = useBatch(batchId);
  const customer = useCustomer(batch.data?.customer.id ?? null);
  const decide = useDecide(batchId);
  const [changes, setChanges] = useState<Record<string, Record<string, unknown>>>({});
  const [confirmReject, setConfirmReject] = useState(false);
  const [traceOpen, setTraceOpen] = useState(false);

  if (batch.isPending) return <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>;
  if (batch.isError) return <p role="alert" className="text-destructive">{t(batch.error instanceof ApiError && batch.error.status === 404 ? "drafts.notFound" : "error.generic")}</p>;

  const b = batch.data;
  const owner = b.owner_id === me.user.id ? me.user.display_name : (me.team_members.find((m) => m.id === b.owner_id)?.display_name ?? "");
  const readOnly = !b.can_decide || b.status !== "pending" || decide.isPending;
  const decided = b.drafts.find((d) => d.decided_at);
  const failure = decide.error
    ? decide.error instanceof ApiError
      ? t([`drafts.errors.${decide.error.code}`, "error.generic"])
      : t("error.generic")
    : null;

  return (
    <section className="max-w-4xl space-y-4">
      <div className="flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-sm text-muted-foreground">
            <Link to="/drafts" className="text-primary hover:underline">{t("nav.drafts")}</Link>
          </p>
          <h1 className="text-2xl font-semibold text-brand-dark">
            {t("drafts.title")}: <span dir="ltr">{b.customer.trade_name}</span>
          </h1>
          <p className="text-sm text-muted-foreground">{t("drafts.createdBy", { name: owner, date: formatDateTime(b.created_at) })}</p>
        </div>
        <span className={cn("rounded-full border px-2.5 py-0.5 text-sm font-medium", STATUS_STYLE[b.status])} role="status">
          {t(`drafts.status.${b.status}`)}
        </span>
      </div>

      {b.status === "pending" && !b.can_decide && <p className="rounded-md bg-muted px-3 py-2 text-sm">{t("drafts.readOnly", { name: owner })}</p>}
      {b.status === "approved" && (
        <p className="flex items-center gap-2 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm">
          <CheckCircle2 className="size-4 text-emerald-700" aria-hidden="true" />
          {t("drafts.approvedNote", { date: decided?.decided_at ? formatDateTime(decided.decided_at) : "" })}{" "}
          <Link to="/outbox" className="text-primary underline">{t("nav.outbox")}</Link>
        </p>
      )}
      {b.status === "rejected" && (
        <p className="flex items-center gap-2 rounded-md border bg-muted px-3 py-2 text-sm">
          <XCircle className="size-4" aria-hidden="true" />
          {t("drafts.rejectedNote", { date: decided?.decided_at ? formatDateTime(decided.decided_at) : "" })}
        </p>
      )}

      <div className="rounded-lg border bg-background p-4 shadow-xs">
        <DraftEditor
          batch={b}
          contacts={customer.data?.contacts ?? []}
          readOnly={readOnly}
          changes={changes}
          onChange={(draftId, field, value) => setChanges((c) => ({ ...c, [draftId]: { ...c[draftId], [field]: value } }))}
        />
      </div>

      {failure && <p role="alert" className="text-sm text-destructive">{failure}</p>}

      <div className="flex flex-wrap items-center gap-2">
        {b.status === "pending" && b.can_decide && !confirmReject && (
          <>
            <Button onClick={() => decide.mutate({ approve: true, edits: editsFrom(b, changes) })} disabled={decide.isPending}>
              {t("drafts.approve")}
            </Button>
            <Button variant="outline" onClick={() => setConfirmReject(true)} disabled={decide.isPending}>
              {t("drafts.reject")}
            </Button>
          </>
        )}
        {b.status === "pending" && b.can_decide && confirmReject && (
          <div role="group" aria-label={t("drafts.confirmRejectLabel")} className="flex flex-wrap items-center gap-2 rounded-md border px-3 py-2 text-sm">
            {t("drafts.confirmReject")}
            <Button variant="destructive" size="sm" onClick={() => decide.mutate({ approve: false }, { onSettled: () => setConfirmReject(false) })}>
              {t("drafts.rejectConfirmed")}
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setConfirmReject(false)}>
              {t("drafts.cancel")}
            </Button>
          </div>
        )}
        {b.trace_id && (
          <Button variant="link" size="sm" className="ms-auto h-auto px-0" onClick={() => setTraceOpen(true)}>
            <ListTree aria-hidden="true" />
            {t("trace.show")}
          </Button>
        )}
      </div>
      <TraceDrawer traceId={traceOpen ? b.trace_id : null} onClose={() => setTraceOpen(false)} />
    </section>
  );
}
