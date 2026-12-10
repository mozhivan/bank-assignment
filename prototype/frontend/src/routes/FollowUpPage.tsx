import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate } from "react-router";

import { NotesInput } from "@/components/followup/NotesInput";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api";
import { useCurrentUser } from "@/lib/auth";
import { useCustomer, useCustomers, useStartFollowUp } from "@/lib/followup";
import { todayIso } from "@/lib/format";

/** Start a Post-Meeting Follow-up (AS-4.1, FR-030): Customer, Contacts who attended, the meeting
 *  date (today by default) and the notes. The result is Drafts, opened for review. */
export function FollowUpPage() {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const navigate = useNavigate();
  const customers = useCustomers();
  const [customerId, setCustomerId] = useState<string | null>(null);
  const customer = useCustomer(customerId);
  const [contactIds, setContactIds] = useState<string[]>([]);
  const [meetingDate, setMeetingDate] = useState(todayIso());
  const [notes, setNotes] = useState("");
  const start = useStartFollowUp();
  const customerFieldId = useId();
  const dateId = useId();

  if (me.user.role !== "rm") {
    return (
      <section className="space-y-2">
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.followUp")}</h1>
        <p className="text-muted-foreground">
          {t("followup.leadOnly")} <Link to="/drafts" className="text-primary underline">{t("nav.drafts")}</Link>
        </p>
      </section>
    );
  }

  const ready = customerId && contactIds.length > 0 && meetingDate && notes.trim() && !start.isPending;
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (!ready) return;
    start.mutate(
      { customer_id: customerId, contact_ids: contactIds, meeting_date: meetingDate, notes },
      { onSuccess: (batch) => void navigate(`/drafts/${batch.batch_id}`) },
    );
  };
  const failure = start.error
    ? start.error instanceof ApiError && start.error.code === "guardrail_blocked"
      ? t("followup.blocked")
      : t("error.generic")
    : null;

  return (
    <section className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.followUp")}</h1>
        <p className="text-sm text-muted-foreground">{t("followup.intro")}</p>
      </div>
      <form onSubmit={submit} className="max-w-3xl space-y-4 rounded-lg border bg-background p-4 shadow-xs">
        <div className="grid gap-4 sm:grid-cols-[1fr_12rem]">
          <div className="space-y-1">
            <label htmlFor={customerFieldId} className="text-sm font-medium">
              {t("followup.customer")}
            </label>
            <select
              id={customerFieldId}
              className="h-10 w-full rounded-md border bg-background px-2 text-sm md:h-9"
              value={customerId ?? ""}
              onChange={(e) => {
                setCustomerId(e.target.value || null);
                setContactIds([]);
              }}
            >
              <option value="">{t("followup.chooseCustomer")}</option>
              {customers.data?.map((c) => (
                <option key={c.id} value={c.id} translate="no">
                  {c.trade_name} ({c.code})
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor={dateId} className="text-sm font-medium">
              {t("followup.meetingDate")}
            </label>
            <Input id={dateId} type="date" value={meetingDate} onChange={(e) => setMeetingDate(e.target.value)} required />
          </div>
        </div>

        {customer.data && (
          <fieldset className="space-y-1">
            <legend className="text-sm font-medium">{t("followup.contacts")}</legend>
            {customer.data.contacts.map((contact) => (
              <label key={contact.id} className="flex items-center gap-2 text-sm max-md:min-h-10">
                <input
                  type="checkbox"
                  checked={contactIds.includes(contact.id)}
                  onChange={(e) => setContactIds((ids) => (e.target.checked ? [...ids, contact.id] : ids.filter((id) => id !== contact.id)))}
                />
                <span dir="ltr">{contact.name}</span>
                <span className="text-muted-foreground">{t(`followup.roles.${contact.role}`, { defaultValue: contact.role })}</span>
              </label>
            ))}
          </fieldset>
        )}

        <NotesInput value={notes} onChange={setNotes} />

        {failure && <p role="alert" className="text-sm text-destructive">{failure}</p>}
        <Button type="submit" disabled={!ready}>
          {start.isPending ? t("followup.creating") : t("followup.create")}
        </Button>
      </form>
    </section>
  );
}
