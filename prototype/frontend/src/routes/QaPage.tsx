import { useTranslation } from "react-i18next";

import { QaChatPanel } from "@/components/qa/QaChatPanel";

/** Policy and product Q&A (US-3), as a chat with the assistant: the page variant, half the page
 *  width and centred. Other pages offer the same conversation in the corner widget (FR-020). */
export function QaPage() {
  const { t } = useTranslation();
  return (
    <section className="mx-auto w-full space-y-4 lg:w-1/2">
      <div>
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.qa")}</h1>
        <p className="text-sm text-muted-foreground">{t("qa.intro")}</p>
      </div>
      <QaChatPanel variant="page" />
    </section>
  );
}
