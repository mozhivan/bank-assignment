import { ExternalLink, X } from "lucide-react";
import { Dialog } from "radix-ui";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { TraceStepItem } from "@/components/trace/TraceStepItem";
import { Button } from "@/components/ui/button";
import { telemetryTraceUrl } from "@/lib/telemetry";
import { useTrace } from "@/lib/traces";

type Props = {
  traceId: string | null;
  onClose: () => void;
  /** Opened from one Digest entry: show that Customer's steps, and the ones that aren't about a
   *  single Customer, until the user asks for the whole trace. */
  customerId?: string;
};

/** The reasoning trace behind any answer (US-5, AS-5.1), shared by the Digest, Q&A and Follow-up. */
export function TraceDrawer({ traceId, onClose, customerId }: Props) {
  const { t } = useTranslation();
  const trace = useTrace(traceId);
  const [showAll, setShowAll] = useState(false);
  // Opened from a button outside the dialog, so Radix has no trigger to return focus to:
  // remember what had focus and go back there on close (NFR-009).
  const returnTo = useRef<HTMLElement | null>(null);

  const steps = trace.data?.steps ?? [];
  const focused = customerId && !showAll ? steps.filter((s) => !s.detail.customer_id || s.detail.customer_id === customerId) : steps;
  const hidden = steps.length - focused.length;

  return (
    <Dialog.Root
      open={traceId !== null}
      onOpenChange={(open) => {
        if (open) return;
        setShowAll(false);
        onClose();
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-black/30" />
        <Dialog.Content
          className="fixed inset-y-0 end-0 z-50 flex w-full max-w-2xl flex-col bg-background shadow-xl focus:outline-none"
          onOpenAutoFocus={() => void (returnTo.current = document.activeElement as HTMLElement | null)}
          onCloseAutoFocus={(event) => {
            if (!returnTo.current?.isConnected) return;
            event.preventDefault();
            returnTo.current.focus();
          }}
        >
          <div className="flex items-start gap-3 border-b p-4">
            <div className="min-w-0 flex-1">
              <Dialog.Title className="text-lg font-semibold text-brand-dark">{t("trace.title")}</Dialog.Title>
              <Dialog.Description className="text-xs text-muted-foreground">
                <span dir="ltr" className="font-mono">{traceId}</span>
                {trace.data && <> · {t("trace.total", { ms: trace.data.duration_ms, count: trace.data.steps.length })}</>}
              </Dialog.Description>
              {traceId && (
                <a
                  href={telemetryTraceUrl(traceId)}
                  target="_blank"
                  rel="noreferrer"
                  className="mt-1 inline-flex items-center gap-1 text-sm text-primary hover:underline"
                >
                  <ExternalLink className="size-3.5" aria-hidden="true" />
                  {t("trace.openInDashboard")}
                </a>
              )}
            </div>
            <Dialog.Close asChild>
              <Button variant="ghost" size="icon" aria-label={t("trace.close")}>
                <X aria-hidden="true" />
              </Button>
            </Dialog.Close>
          </div>

          <div className="flex-1 overflow-y-auto p-4">
            {trace.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
            {trace.isError && <p role="alert" className="text-destructive">{t("trace.unavailable")}</p>}
            {trace.data && (
              <>
                {hidden > 0 && (
                  <p className="mb-3 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                    {t("trace.focused", { count: hidden })}
                    <Button variant="link" size="sm" className="h-auto px-0" onClick={() => setShowAll(true)}>
                      {t("trace.showAll")}
                    </Button>
                  </p>
                )}
                <ol className="space-y-2" aria-label={t("trace.steps")}>
                  {focused.map((step) => (
                    <TraceStepItem key={step.seq} step={step} />
                  ))}
                </ol>
              </>
            )}
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
