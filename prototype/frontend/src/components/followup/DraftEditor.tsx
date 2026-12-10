import { useId, useState } from "react";
import { useTranslation } from "react-i18next";

import { Input } from "@/components/ui/input";
import type { Batch, CallReportPayload, Contact, Draft, Edit, TaskPayload } from "@/lib/followup";
import { formatDate } from "@/lib/format";

type Changes = Record<string, Record<string, unknown>>;

/** A field's value as the RM sees it: their edit if they made one, else the Draft's. */
function current<P extends object, F extends keyof P & string>(draft: { id: string; payload: P }, changes: Changes, field: F): P[F] {
  return (changes[draft.id]?.[field] ?? draft.payload[field]) as P[F];
}

const lines = (text: string) => text.split("\n").map((l) => l.trim()).filter(Boolean);
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

/** The RM's edits as the approve endpoint takes them: only the fields that changed (FR-041). */
export function editsFrom(batch: Batch, changes: Changes): Edit[] {
  return batch.drafts.flatMap((draft) => {
    const changed = Object.entries(changes[draft.id] ?? {}).filter(([field, value]) => !same(value, (draft.payload as Record<string, unknown>)[field]));
    return changed.length ? [{ draft_id: draft.id, changes: Object.fromEntries(changed) }] : [];
  });
}

/** `labelIsData`: the label is seeded data (a product and document), not interface text. */
function Field({ label, children, hint, labelIsData }: { label: string; children: (id: string) => React.ReactNode; hint?: React.ReactNode; labelIsData?: boolean }) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="text-sm font-medium" translate={labelIsData ? "no" : undefined}>
        {label}
      </label>
      {children(id)}
      {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
    </div>
  );
}

const area = "w-full rounded-md border bg-background p-2 text-sm read-only:bg-muted/50";

/** Editable Drafts (AS-4.4, FR-041): the Call Report, each Follow-up Task and the email. Read-only
 *  for anyone who can't decide, and once decided (AS-4.8). Generated text stays English, LTR. */
export function DraftEditor({
  batch,
  contacts,
  readOnly,
  changes,
  onChange,
}: {
  batch: Batch;
  contacts: Contact[];
  readOnly: boolean;
  changes: Changes;
  onChange: (draftId: string, field: string, value: unknown) => void;
}) {
  const { t } = useTranslation();
  const report = batch.drafts.find((d) => d.kind === "call_report") as Extract<Draft, { kind: "call_report" }> | undefined;
  const tasks = batch.drafts.filter((d): d is Extract<Draft, { kind: "task" }> => d.kind === "task");
  const email = batch.drafts.find((d) => d.kind === "email") as Extract<Draft, { kind: "email" }> | undefined;
  const set = (draftId: string, field: string) => (v: unknown) => onChange(draftId, field, v);

  return (
    <div className="space-y-6">
      {report && <CallReportSection draft={report} changes={changes} set={(f) => set(report.id, f)} readOnly={readOnly} />}

      <section className="space-y-3" aria-labelledby="tasks-heading">
        <h2 id="tasks-heading" className="text-lg font-semibold text-brand-dark">{t("drafts.tasks")}</h2>
        {tasks.length === 0 && <p className="text-sm text-muted-foreground">{t("drafts.noTasks")}</p>}
        <ol className="space-y-3">
          {tasks.map((task, i) => {
            const v = <F extends keyof TaskPayload & string,>(f: F) => current(task, changes, f);
            return (
              <li key={task.id} className="grid gap-3 rounded-md border p-3 sm:grid-cols-[1fr_11rem]">
                <Field label={t("drafts.taskDescription", { n: i + 1 })}>
                  {(id) => <Input id={id} dir="ltr" lang="en" value={v("description")} readOnly={readOnly} onChange={(e) => set(task.id, "description")(e.target.value)} />}
                </Field>
                <Field
                  label={t("drafts.taskDue", { n: i + 1 })}
                  hint={
                    task.payload.due_date_from_notes && task.payload.due_text ? (
                      <>
                        {t("drafts.dueFromNotes")} <q dir="ltr" lang="en">{task.payload.due_text}</q>
                      </>
                    ) : (
                      t("drafts.dueDefault")
                    )
                  }
                >
                  {(id) => <Input id={id} type="date" value={v("due_date")} readOnly={readOnly} onChange={(e) => set(task.id, "due_date")(e.target.value)} />}
                </Field>
                <p className="text-xs text-muted-foreground sm:col-span-2">{t("drafts.owner", { name: task.payload.owner_name })}</p>
              </li>
            );
          })}
        </ol>
      </section>

      {email && (
        <section className="space-y-3" aria-labelledby="email-heading">
          <h2 id="email-heading" className="text-lg font-semibold text-brand-dark">{t("drafts.email")}</h2>
          <Field label={t("drafts.to")} hint={current(email, changes, "to_contact_id") === email.payload.to_contact_id ? <span dir="ltr" className="break-all">{email.payload.to_email}</span> : undefined}>
            {(id) => (
              <select
                id={id}
                className="h-10 w-full rounded-md border bg-background px-2 text-sm disabled:bg-muted/50 md:h-9"
                value={current(email, changes, "to_contact_id")}
                disabled={readOnly}
                onChange={(e) => set(email.id, "to_contact_id")(e.target.value)}
              >
                {(contacts.length ? contacts : [{ id: email.payload.to_contact_id, name: email.payload.to_name }]).map((c) => (
                  <option key={c.id} value={c.id} translate="no">
                    {c.name}
                  </option>
                ))}
              </select>
            )}
          </Field>
          <Field label={t("drafts.subject")}>
            {(id) => <Input id={id} dir="ltr" lang="en" value={current(email, changes, "subject")} readOnly={readOnly} onChange={(e) => set(email.id, "subject")(e.target.value)} />}
          </Field>
          <Field label={t("drafts.body")}>
            {(id) => (
              <textarea id={id} dir="ltr" lang="en" rows={12} className={area} value={current(email, changes, "body")} readOnly={readOnly} onChange={(e) => set(email.id, "body")(e.target.value)} />
            )}
          </Field>
        </section>
      )}
    </div>
  );
}

function CallReportSection({
  draft,
  changes,
  set,
  readOnly,
}: {
  draft: Extract<Draft, { kind: "call_report" }>;
  changes: Changes;
  set: (field: string) => (v: unknown) => void;
  readOnly: boolean;
}) {
  const { t } = useTranslation();
  // List fields are edited one item per line; the raw text is kept while typing, so a blank
  // line being typed doesn't vanish under the cursor.
  const [raw, setRaw] = useState<Record<string, string>>({});
  const value = <F extends keyof CallReportPayload & string,>(field: F) => current(draft, changes, field);
  const listField = (field: "customer_needs" | "risks") => ({
    value: raw[field] ?? value(field).join("\n"),
    onChange: (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      setRaw((r) => ({ ...r, [field]: e.target.value }));
      set(field)(lines(e.target.value));
    },
  });
  const opportunities = value("sales_opportunities");

  return (
    <section className="space-y-3" aria-labelledby="report-heading">
      <h2 id="report-heading" className="text-lg font-semibold text-brand-dark">{t("drafts.callReport")}</h2>
      <div className="grid gap-3 sm:grid-cols-[1fr_11rem]">
        <Field label={t("drafts.summary")}>
          {(id) => <textarea id={id} dir="ltr" lang="en" rows={4} className={area} value={value("summary")} readOnly={readOnly} onChange={(e) => set("summary")(e.target.value)} />}
        </Field>
        <Field label={t("followup.meetingDate")} hint={formatDate(draft.payload.meeting_date)}>
          {(id) => <Input id={id} type="date" value={value("meeting_date")} readOnly={readOnly} onChange={(e) => set("meeting_date")(e.target.value)} />}
        </Field>
      </div>
      <Field label={t("drafts.needs")} hint={t("drafts.onePerLine")}>
        {(id) => <textarea id={id} dir="ltr" lang="en" rows={3} className={area} readOnly={readOnly} {...listField("customer_needs")} />}
      </Field>
      <div className="space-y-2">
        <h3 className="text-sm font-medium">{t("drafts.opportunities")}</h3>
        {opportunities.length === 0 && <p className="text-sm text-muted-foreground">{t("drafts.noOpportunities")}</p>}
        {opportunities.map((o, i) => (
          <Field
            key={i}
            label={o.product ? `${o.product} (${o.doc_id})` : t("drafts.opportunityNoProduct")}
            labelIsData={!!o.product}
          >
            {(id) => (
              <Input
                id={id}
                dir="ltr"
                lang="en"
                value={o.description}
                readOnly={readOnly}
                onChange={(e) => set("sales_opportunities")(opportunities.map((x, j) => (j === i ? { ...x, description: e.target.value } : x)))}
              />
            )}
          </Field>
        ))}
      </div>
      <Field label={t("drafts.risks")} hint={t("drafts.risksInternal")}>
        {(id) => <textarea id={id} dir="ltr" lang="en" rows={3} className={area} readOnly={readOnly} {...listField("risks")} />}
      </Field>
    </section>
  );
}
