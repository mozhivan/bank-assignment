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

/** One ranked Customer (AS-2.2): Alert chips with their figures, the reason and talking points.
 *  The reason and talking points are generated, so they stay English, left to right (AS-7.2). */
export function DigestEntryCard({ entry, rank, onShowTrace }: { entry: DigestEntry; rank: number; onShowTrace?: (traceId: string) => void }) {
  const { t } = useTranslation();
  return (
    <article aria-labelledby={`entry-${entry.customer.id}`} className="rounded-lg border bg-background p-4 shadow-xs">
      <header className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className="text-sm font-semibold text-muted-foreground" aria-label={t("digest.rank", { rank })}>
          {rank}
        </span>
        <h2 id={`entry-${entry.customer.id}`} className="text-lg font-semibold text-brand-dark">
          <span dir="ltr">{entry.customer.trade_name}</span>
        </h2>
        <span className="text-xs text-muted-foreground" dir="ltr">
          {entry.customer.code}
        </span>
        <span className="ms-auto text-sm text-muted-foreground">
          {t("digest.exposure", { amount: formatAed(entry.exposure_aed) })}
        </span>
      </header>

      <ul className="mt-3 space-y-2" aria-label={t("digest.alerts")}>
        {entry.alerts.map((alert) => (
          <li key={alert.alert_type} className="flex flex-wrap items-start gap-2 text-sm">
            <span className={cn("inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium", SEVERITY_STYLE[alert.severity])}>
              {t(`alertTypes.${alert.alert_type}`)}{" "}
              <span aria-hidden="true">·</span>{" "}
              {t(`severity.${alert.severity}`)}
            </span>
            <span className="min-w-0 flex-1">
              <AlertFigures alert={alert} />
            </span>
          </li>
        ))}
      </ul>

      {entry.reason ? (
        <div className="mt-3 space-y-2" dir="ltr" lang="en">
          <p className="text-sm">{entry.reason}</p>
          {entry.talking_points.length > 0 && (
            <ul className="list-disc space-y-1 ps-5 text-sm text-muted-foreground" aria-label={t("digest.talkingPoints")}>
              {entry.talking_points.map((point) => (
                <li key={point}>{point}</li>
              ))}
            </ul>
          )}
        </div>
      ) : (
        <p className="mt-3 text-sm text-muted-foreground" role="note">
          {t("digest.noReason")}
        </p>
      )}

      {onShowTrace && (
        <Button variant="link" size="sm" className="mt-2 h-auto px-0" onClick={() => onShowTrace(entry.trace_id)}>
          <ListTree aria-hidden="true" />
          {t("trace.show")}
        </Button>
      )}
    </article>
  );
}
