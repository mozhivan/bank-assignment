import { FlaskConical } from "lucide-react";
import { useTranslation } from "react-i18next";

import { Badge } from "@/components/ui/badge";

/** Always on screen (NFR-007): nothing here is a real Customer, policy or price. */
export function SyntheticBadge() {
  const { t } = useTranslation();
  return (
    <Badge className="border-brand-lime bg-brand-lime/25 text-brand-dark" variant="outline" role="status">
      <FlaskConical aria-hidden="true" />
      <span className="lg:hidden">{t("app.syntheticBadgeShort")}</span>
      <span className="hidden lg:inline">{t("app.syntheticBadge")}</span>
    </Badge>
  );
}
