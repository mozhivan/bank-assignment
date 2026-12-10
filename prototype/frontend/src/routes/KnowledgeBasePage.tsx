import { useTranslation } from "react-i18next";

import { useDocuments, useIngestionRuns } from "@/lib/kb";
import { formatDate, formatDateTime, formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";

const th = "px-3 py-2 text-start font-medium text-muted-foreground";
// Below md every row is a card and every cell a "label: value" line, from its data-label (ticket 51).
const td =
  "px-3 py-2 max-md:flex max-md:justify-between max-md:gap-3 max-md:px-0 max-md:py-0.5 max-md:text-start max-md:before:font-medium max-md:before:text-muted-foreground max-md:before:content-[attr(data-label)]";
const table = "w-full text-sm max-md:block";
const thead = "border-b max-md:sr-only";
const tbody = "divide-y max-md:block";
const tr = "max-md:block max-md:px-4 max-md:py-3";

/** Reference Documents and ingestion history (US-6). Restricted Documents are not listed, for any
 *  role (AS-6.2); whether Q&A may cite them is the backend's rule (FR-004). Document titles, types
 *  and sections are the documents' own English (FR-111); labels around them follow the interface
 *  language. */
export function KnowledgeBasePage() {
  const { t } = useTranslation();
  const documents = useDocuments();
  const runs = useIngestionRuns();
  const listed = documents.data?.documents.filter((d) => d.access_level !== "restricted");

  return (
    <section className="space-y-8">
      <div className="space-y-3">
        <div>
          <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.knowledge")}</h1>
          <p className="text-sm text-muted-foreground">{t("kb.intro")}</p>
        </div>
        {documents.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
        {documents.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
        {listed && (
          <div className="overflow-x-auto rounded-lg border bg-background">
            <table className={table} role="table">
              <caption className="sr-only">{t("kb.documents")}</caption>
              <thead className={thead} role="rowgroup">
                <tr role="row">
                  <th role="columnheader" className={th}>{t("kb.id")}</th>
                  <th role="columnheader" className={th}>{t("kb.title")}</th>
                  <th role="columnheader" className={th}>{t("kb.type")}</th>
                  <th role="columnheader" className={th}>{t("kb.format")}</th>
                  <th role="columnheader" className={th}>{t("kb.version")}</th>
                  <th role="columnheader" className={th}>{t("kb.effectiveDate")}</th>
                  <th role="columnheader" className={th}>{t("kb.status")}</th>
                  <th role="columnheader" className={th}>{t("kb.access")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.passages")}</th>
                </tr>
              </thead>
              <tbody className={tbody} role="rowgroup">
                {listed.map((d) => (
                  <tr key={`${d.doc_id}-${d.version}`} role="row" className={cn(tr, d.status === "superseded" && "text-muted-foreground")}>
                    <td role="cell" data-label={t("kb.id")} className={cn(td, "whitespace-nowrap")} dir="ltr">{d.doc_id}</td>
                    <td role="cell" data-label={t("kb.title")} className={td} dir="ltr" lang="en">{d.title}</td>
                    <td role="cell" data-label={t("kb.type")} className={td}>{d.type ? t(`kb.types.${typeKey(d.type)}`, { defaultValue: d.type }) : ""}</td>
                    <td role="cell" data-label={t("kb.format")} className={td} dir="ltr">{d.format?.toUpperCase()}</td>
                    <td role="cell" data-label={t("kb.version")} className={td} dir="ltr">v{d.version}</td>
                    <td role="cell" data-label={t("kb.effectiveDate")} className={cn(td, "whitespace-nowrap")}>{d.effective_date ? formatDate(d.effective_date) : ""}</td>
                    <td role="cell" data-label={t("kb.status")} className={td}>{d.status ? t(`kb.statuses.${d.status}`) : ""}</td>
                    <td role="cell" data-label={t("kb.access")} className={td}>{t("kb.standard")}</td>
                    <td role="cell" data-label={t("kb.passages")} className={cn(td, "text-end")}>{d.passage_count ?? ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="space-y-3">
        <h2 className="text-lg font-semibold text-brand-dark">{t("kb.runs")}</h2>
        {runs.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
        {runs.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
        {runs.data && runs.data.runs.length === 0 && <p className="text-muted-foreground">{t("kb.noRuns")}</p>}
        {runs.data && runs.data.runs.length > 0 && (
          <div className="overflow-x-auto rounded-lg border bg-background">
            <table className={table} role="table">
              <caption className="sr-only">{t("kb.runs")}</caption>
              <thead className={thead} role="rowgroup">
                <tr role="row">
                  <th role="columnheader" className={th}>{t("kb.started")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.duration")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.added")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.changed")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.unchanged")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.failed")}</th>
                  <th role="columnheader" className={cn(th, "text-end")}>{t("kb.quarantined")}</th>
                </tr>
              </thead>
              <tbody className={tbody} role="rowgroup">
                {runs.data.runs.map((run) => (
                  <tr key={run.id} role="row" className={tr}>
                    <td role="cell" data-label={t("kb.started")} className={cn(td, "whitespace-nowrap")}>
                      {formatDateTime(run.started_at)}
                      {run.failures.length > 0 && (
                        <ul className="mt-1 text-xs text-destructive" aria-label={t("kb.failures")} dir="ltr">
                          {run.failures.map((f) => (
                            <li key={f.source_path}>{f.reason ? `${f.source_path}: ${f.reason}` : f.source_path}</li>
                          ))}
                        </ul>
                      )}
                    </td>
                    <td role="cell" data-label={t("kb.duration")} className={cn(td, "text-end")} dir="ltr">{run.duration_s === null ? "" : `${formatNumber(run.duration_s)} s`}</td>
                    <td role="cell" data-label={t("kb.added")} className={cn(td, "text-end")}>{run.added}</td>
                    <td role="cell" data-label={t("kb.changed")} className={cn(td, "text-end")}>{run.changed}</td>
                    <td role="cell" data-label={t("kb.unchanged")} className={cn(td, "text-end")}>{run.unchanged}</td>
                    <td role="cell" data-label={t("kb.failed")} className={cn(td, "text-end", run.failed > 0 && "font-semibold text-destructive")}>{run.failed}</td>
                    <td role="cell" data-label={t("kb.quarantined")} className={cn(td, "text-end")}>{run.quarantined}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}

/** "Product Sheet" → "product_sheet": the i18n key of a Reference Document type (ticket 46). */
function typeKey(type: string): string {
  return type.toLowerCase().replace(/\s+/g, "_");
}
