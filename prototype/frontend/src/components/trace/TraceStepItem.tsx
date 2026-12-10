import { Bot, FileOutput, ListChecks, MessageSquareText, Search, ShieldCheck, ShieldX, Wrench, type LucideIcon } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { StepKind, TraceStep } from "@/lib/traces";
import { cn } from "@/lib/utils";

const ICONS: Record<StepKind, LucideIcon> = {
  input: MessageSquareText,
  guardrail: ShieldCheck,
  retrieval: Search,
  tool: Wrench,
  model: Bot,
  rule: ListChecks,
  output: FileOutput,
};

const isMock = (step: TraceStep) => step.kind === "model" && (step.detail.provider === "mock" || step.name.includes("MOCK"));

/** Everything else in `detail`, for the expandable section: retrieval's passages get their own table. */
function otherDetail(step: TraceStep): Record<string, unknown> {
  const { passages: _p, excluded: _e, ...rest } = step.detail;
  return rest;
}

/** One step of a trace (AS-5.1): what ran, whether a guardrail passed, scores and exclusions for
 *  retrieval, arguments and results for tools, prompt and response for the model, and how long. */
export function TraceStepItem({ step }: { step: TraceStep }) {
  const { t } = useTranslation();
  const Icon = step.kind === "guardrail" && step.passed === false ? ShieldX : ICONS[step.kind] ?? ListChecks;
  const detail = otherDetail(step);
  const hasMore = step.input_summary || step.output_summary || Object.keys(detail).length > 0;

  return (
    <li aria-label={t("trace.stepLabel", { seq: step.seq, kind: t(`trace.kinds.${step.kind}`) })} data-kind={step.kind} className="rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Icon className={cn("size-4", step.passed === false ? "text-destructive" : "text-primary")} aria-hidden="true" />
        <span className="text-xs text-muted-foreground">{t(`trace.kinds.${step.kind}`)}</span>
        <span className="font-medium" dir="ltr">{step.name}</span>
        {isMock(step) && <span className="rounded bg-brand-lime/40 px-1.5 text-xs font-semibold">MOCK</span>}
        {step.passed !== null && (
          <span className={cn("rounded px-1.5 text-xs font-medium", step.passed ? "bg-emerald-50 text-emerald-800" : "bg-red-50 text-red-800")}>
            {t(step.passed ? "trace.passed" : "trace.failed")}
          </span>
        )}
        <span className="ms-auto text-xs text-muted-foreground" dir="ltr">
          {step.duration_ms} ms
        </span>
      </div>

      {step.kind === "retrieval" && step.detail.excluded && (
        <p className="mt-2 text-xs text-muted-foreground">
          {t("trace.excluded", {
            restricted: step.detail.excluded.restricted ?? 0,
            superseded: step.detail.excluded.superseded ?? 0,
            quarantined: step.detail.excluded.quarantined ?? 0,
          })}
        </p>
      )}
      {step.kind === "retrieval" && step.detail.passages && step.detail.passages.length > 0 && (
        // The table scrolls inside the drawer on a phone, never the page (ticket 51).
        <div className="mt-2 overflow-x-auto">
          <table className="w-full min-w-md text-xs" dir="ltr">
            <caption className="sr-only">{t("trace.passages")}</caption>
            <thead className="text-muted-foreground">
              <tr>
                <th className="text-start font-normal">{t("trace.columns.document")}</th>
                <th className="text-start font-normal">{t("trace.columns.section")}</th>
                <th className="text-end font-normal">{t("trace.columns.score")}</th>
                <th className="text-end font-normal">{t("trace.columns.cosine")}</th>
                <th className="text-end font-normal">{t("trace.columns.textRank")}</th>
                <th className="text-end font-normal">{t("trace.columns.vectorRank")}</th>
              </tr>
            </thead>
            <tbody>
              {step.detail.passages.map((p) => (
                <tr key={p.passage_id}>
                  <td>{p.doc_id} v{p.version}</td>
                  <td>{p.section_path}</td>
                  <td className="text-end">{p.score.toFixed(4)}</td>
                  <td className="text-end">{p.cosine?.toFixed(3) ?? "–"}</td>
                  <td className="text-end">{p.fts_rank ?? "–"}</td>
                  <td className="text-end">{p.vector_rank ?? "–"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {hasMore && (
        <details className="mt-2 text-xs">
          <summary className="cursor-pointer text-muted-foreground">{t("trace.more")}</summary>
          <div className="mt-2 space-y-2">
            {step.input_summary && (
              <div>
                <div className="font-medium">{t(step.kind === "tool" ? "trace.parts.arguments" : step.kind === "model" ? "trace.parts.prompt" : "trace.parts.input")}</div>
                <pre dir="ltr" lang="en" className="whitespace-pre-wrap break-words rounded bg-muted p-2">{step.input_summary}</pre>
              </div>
            )}
            {step.output_summary && (
              <div>
                <div className="font-medium">{t(step.kind === "tool" ? "trace.parts.result" : step.kind === "model" ? "trace.parts.response" : "trace.parts.output")}</div>
                <pre dir="ltr" lang="en" className="whitespace-pre-wrap break-words rounded bg-muted p-2">{step.output_summary}</pre>
              </div>
            )}
            {Object.keys(detail).length > 0 && (
              <div>
                <div className="font-medium">{t("trace.parts.detail")}</div>
                <pre dir="ltr" lang="en" className="whitespace-pre-wrap break-words rounded bg-muted p-2">{JSON.stringify(detail, null, 2)}</pre>
              </div>
            )}
          </div>
        </details>
      )}
    </li>
  );
}
