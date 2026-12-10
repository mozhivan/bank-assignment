import { Mail } from "lucide-react";
import { useTranslation } from "react-i18next";

import { RmPicker, useChosenRm } from "@/components/RmPicker";
import { useOutbox } from "@/lib/followup";
import { formatDateTime } from "@/lib/format";

/** Approved emails with recipient, subject, body and approval time (FR-045). Nothing is sent. */
export function OutboxPage() {
  const { t } = useTranslation();
  const outbox = useOutbox(useChosenRm());

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-end gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.outbox")}</h1>
          <p className="text-sm text-muted-foreground">{t("outbox.neverSent")}</p>
        </div>
        <RmPicker label={t("drafts.rm")} />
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
                  {t("outbox.to")} <span dir="ltr" className="break-all">{email.to_name} &lt;{email.to_email}&gt;</span>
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
