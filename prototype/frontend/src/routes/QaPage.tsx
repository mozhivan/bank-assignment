import { useState } from "react";
import { useTranslation } from "react-i18next";

import { QaChat } from "@/components/qa/QaChat";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { useCatalogue } from "@/lib/qa";

/** Policy and product Q&A (US-3), as a chat with the assistant. */
export function QaPage() {
  const { t } = useTranslation();
  const catalogue = useCatalogue();
  const [traceId, setTraceId] = useState<string | null>(null);

  return (
    <section className="space-y-4">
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
