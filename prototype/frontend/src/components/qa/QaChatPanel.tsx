import { useState } from "react";
import { useTranslation } from "react-i18next";

import { QaChat } from "@/components/qa/QaChat";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { cn } from "@/lib/utils";
import { useCatalogue } from "@/lib/qa";

/** The chat with its catalogue and trace drawer: what the Q&A page and the corner widget share. */
export function QaChatPanel({ variant, autoFocus = false }: { variant: "page" | "widget"; autoFocus?: boolean }) {
  const { t } = useTranslation();
  const catalogue = useCatalogue();
  const [traceId, setTraceId] = useState<string | null>(null);
  const note = cn("text-sm", variant === "widget" && "p-4");
  return (
    <>
      {catalogue.isPending && <p role="status" className={cn(note, "text-muted-foreground")}>{t("auth.loading")}</p>}
      {catalogue.isError && <p role="alert" className={cn(note, "text-destructive")}>{t("error.generic")}</p>}
      {catalogue.data && <QaChat catalogue={catalogue.data} onShowTrace={setTraceId} variant={variant} autoFocus={autoFocus} />}
      <TraceDrawer traceId={traceId} onClose={() => setTraceId(null)} />
    </>
  );
}
