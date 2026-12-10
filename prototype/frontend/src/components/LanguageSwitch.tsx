import { Languages } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Button } from "@/components/ui/button";

/** Toggles English ↔ Arabic. The label is always written in the language it switches to. */
export function LanguageSwitch() {
  const { t, i18n } = useTranslation();
  const next = i18n.language === "ar" ? "en" : "ar";
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={() => void i18n.changeLanguage(next)}
      title={t("language.label")}
      lang={next}
    >
      <Languages className="max-sm:hidden" aria-hidden="true" />
      {t("language.switchTo")}
    </Button>
  );
}
