import { useTranslation } from "react-i18next";

/** Stand-in for each page until its task builds it (T-050 to T-055). */
export function PlaceholderPage({ titleKey }: { titleKey: string }) {
  const { t } = useTranslation();
  return (
    <section>
      <h1 className="text-2xl font-semibold text-brand-dark">{t(titleKey)}</h1>
      <p className="mt-2 text-muted-foreground">{t("page.comingSoon")}</p>
    </section>
  );
}
