import { useTranslation } from "react-i18next";

import { LanguageSwitch } from "@/components/LanguageSwitch";
import { SyntheticBadge } from "@/components/SyntheticBadge";

/** Sign-in page shell; the form and the "Demo only" panel arrive in T-050. */
export function LoginPage() {
  const { t } = useTranslation();
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-muted px-4">
      <div className="flex items-center gap-3">
        <SyntheticBadge />
        <LanguageSwitch />
      </div>
      <main className="w-full max-w-sm rounded-lg border bg-background p-6 shadow-sm">
        <img src="/brand/cbd-logo.svg" alt={t("app.bank")} className="mb-4 h-10 w-auto" />
        <h1 className="text-xl font-semibold text-brand-dark">{t("page.login")}</h1>
        <p className="mt-2 text-sm text-muted-foreground">{t("page.comingSoon")}</p>
      </main>
    </div>
  );
}
