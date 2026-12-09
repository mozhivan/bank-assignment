import { Mail } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";

import { useCurrentUser } from "@/lib/auth";
import { useOutbox } from "@/lib/followup";
import { formatDateTime } from "@/lib/format";

/** Approved emails with recipient, subject, body and approval time (FR-045). Nothing is sent. */
export function OutboxPage() {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const [params, setParams] = useSearchParams();
  const isLead = me.user.role === "team_lead";
  const rmId = isLead ? (me.team_members.find((m) => m.id === params.get("rm"))?.id ?? null) : null;
  const outbox = useOutbox(rmId);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.outbox")}</h1>
          <p className="text-sm text-muted-foreground">{t("outbox.neverSent")}</p>
        </div>
        {isLead && (
          <label className="ms-auto flex items-center gap-2 text-sm">
            {t("drafts.rm")}
            <select className="h-9 rounded-md border bg-background px-2" value={rmId ?? ""} onChange={(e) => setParams(e.target.value ? { rm: e.target.value } : {}, { replace: true })}>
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
      {outbox.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
      {outbox.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {outbox.data && outbox.data.emails.length === 0 && <p className="text-muted-foreground">{t("outbox.empty")}</p>}
      {outbox.data && outbox.data.emails.length > 0 && (
        <ul className="space-y-3" aria-label={t("outbox.list")}>
          {outbox.data.emails.map((email) => (
            <li key={email.id}>
              <article className="rounded-lg border bg-background p-4 shadow-xs" aria-labelledby={`email-${email.id}`}>
                <header className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                  <Mail className="size-4 self-center text-primary" aria-hidden="true" />
                  <h2 id={`email-${email.id}`} className="font-semibold" dir="ltr" lang="en">{email.subject}</h2>
                  <span className="ms-auto text-sm text-muted-foreground">{t("outbox.approvedAt", { date: formatDateTime(email.approved_at) })}</span>
                </header>
                <p className="mt-1 text-sm">
                  {t("outbox.to")} <span dir="ltr">{email.to_name} &lt;{email.to_email}&gt;</span>
                </p>
                <pre className="mt-3 font-sans text-sm whitespace-pre-wrap" dir="ltr" lang="en">{email.body}</pre>
              </article>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
