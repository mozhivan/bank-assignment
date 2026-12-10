import { ListTree } from "lucide-react";
import { useTranslation } from "react-i18next";

import { AlertFigures } from "@/components/digest/AlertFigures";
import { Button } from "@/components/ui/button";
import type { DigestEntry, Severity } from "@/lib/digest";
import { formatAed } from "@/lib/format";
import { cn } from "@/lib/utils";

const SEVERITY_STYLE: Record<Severity, string> = {
  High: "border-red-300 bg-red-50 text-red-800",
  Medium: "border-amber-300 bg-amber-50 text-amber-900",
  Low: "border-slate-300 bg-slate-50 text-slate-700",
};

/** The card's start edge takes the colour of its highest Alert severity. */
const SEVERITY_ACCENT: Record<Severity, string> = {
  High: "border-s-red-500",
  Medium: "border-s-amber-500",
  Low: "border-s-slate-400",
};
const SEVERITY_ORDER: Severity[] = ["High", "Medium", "Low"];

/** One ranked Customer (AS-2.2), compact enough for two columns: Alert chips with their figures,
 *  the reason and talking points. The reason and talking points are generated, so they stay
 *  English, left to right (AS-7.2). */
export function DigestEntryCard({ entry, rank, onShowTrace }: { entry: DigestEntry; rank: number; onShowTrace?: (traceId: string) => void }) {
  const { t } = useTranslation();
  const highest = SEVERITY_ORDER.find((s) => entry.alerts.some((a) => a.severity === s)) ?? "Low";
  return (
    <article
      aria-labelledby={`entry-${entry.customer.id}`}
      data-severity={highest}
      className={cn(
        "rounded-lg border border-s-4 bg-background p-3 shadow-xs transition-shadow hover:shadow-md",
        SEVERITY_ACCENT[highest],
      )}
    >
      <header className="flex items-start gap-2.5">
        <span
          className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-brand-dark text-xs font-semibold text-white"
          aria-label={t("digest.rank", { rank })}
        >
          {rank}
        </span>
        <div className="min-w-0 flex-1">
          <h2 id={`entry-${entry.customer.id}`} className="text-base leading-tight font-semibold text-brand-dark">
            <span dir="ltr">{entry.customer.trade_name}</span>
          </h2>
          <p className="mt-0.5 flex flex-wrap gap-x-2 text-xs text-muted-foreground">
            <span dir="ltr">{entry.customer.code}</span>
            <span aria-hidden="true">·</span>
            <span>{t("digest.exposure", { amount: formatAed(entry.exposure_aed) })}</span>
          </p>
        </div>
      </header>

      <ul className="mt-2.5 space-y-1.5" aria-label={t("digest.alerts")}>
        {entry.alerts.map((alert) => (
          <li key={alert.alert_type} className="flex flex-wrap items-start gap-x-2 gap-y-1 text-sm leading-snug">
            <span className={cn("inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium", SEVERITY_STYLE[alert.severity])}>
              {t(`alertTypes.${alert.alert_type}`)}{" "}
              <span aria-hidden="true">·</span>{" "}
              {t(`severity.${alert.severity}`)}
            </span>
            <span className="min-w-0 flex-1 break-words max-sm:basis-full">
              <AlertFigures alert={alert} />
            </span>
          </li>
        ))}
      </ul>

      {entry.reason ? (
        <div className="mt-2.5 space-y-1 border-t pt-2.5" dir="ltr" lang="en">
          <p className="text-sm leading-snug">{entry.reason}</p>
          {entry.talking_points.length > 0 && (
            <ul className="list-disc space-y-0.5 ps-5 text-xs leading-snug text-muted-foreground" aria-label={t("digest.talkingPoints")}>
              {entry.talking_points.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          )}
        </div>
      ) : (
        <p className="mt-2.5 border-t pt-2.5 text-sm text-muted-foreground" role="note">
          {t("digest.noReason")}
        </p>
      )}

      {onShowTrace && (
        <Button variant="link" size="sm" className="mt-1 h-auto px-0 text-xs" onClick={() => onShowTrace(entry.trace_id)}>
          <ListTree aria-hidden="true" />
          {t("trace.show")}
        </Button>
      )}
    </article>
  );
}
