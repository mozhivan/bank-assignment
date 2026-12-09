import { useState } from "react";
import { useTranslation } from "react-i18next";

import { QaChat } from "@/components/qa/QaChat";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { useCatalogue } from "@/lib/qa";

/** Policy and product Q&A (US-3), as a chat with the assistant: the page variant, half the page
 *  width and centred. Other pages offer the same conversation in the corner widget (FR-020). */
export function QaPage() {
  const { t } = useTranslation();
  const catalogue = useCatalogue();
  const [traceId, setTraceId] = useState<string | null>(null);

  return (
    <section className="mx-auto w-full space-y-4 lg:w-1/2">
      <div>
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.qa")}</h1>
        <p className="text-sm text-muted-foreground">{t("qa.intro")}</p>
      </div>
      {catalogue.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
      {catalogue.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
      {catalogue.data && <QaChat catalogue={catalogue.data} onShowTrace={setTraceId} />}
      <TraceDrawer traceId={traceId} onClose={() => setTraceId(null)} />
    </section>
  );
}
