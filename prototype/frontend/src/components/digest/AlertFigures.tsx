import { useTranslation } from "react-i18next";

import type { DigestAlert } from "@/lib/digest";
import { formatAed, formatDate, formatNumber } from "@/lib/format";

/** The key figures that raised an Alert (AS-2.2), one line per Alert Type. */
export function AlertFigures({ alert }: { alert: DigestAlert }) {
  const { t } = useTranslation();
  const f = alert.figures;
  const n = (key: string) => Number(f[key]);
  const s = (key: string) => String(f[key]);
  const days = (key: string) => t("digest.days", { count: Math.abs(n(key)) });

  switch (alert.alert_type) {
    case "Overdraft Limit Breach":
      return <>{t("digest.figures.overdraft", { pct: formatNumber(n("utilisation_pct")), used: formatAed(n("utilised_aed")), limit: formatAed(n("limit_aed")) })}</>;
    case "KYC Review Due":
      return <>{t(n("days_to_due") < 0 ? "digest.figures.kycOverdue" : "digest.figures.kyc", { date: formatDate(s("due_on")), days: days("days_to_due") })}</>;
    case "Facility Expiry":
      return (
        <>
          {t("digest.figures.expiry", {
            kind: t(`digest.facilityKinds.${s("facility_kind")}`, { defaultValue: s("facility_kind") }),
            limit: formatAed(n("limit_aed")),
            date: formatDate(s("expires_on")),
            days: days("days_to_expiry"),
          })}
        </>
      );
    case "Unusual Payment":
      return (
        <>
          {t("digest.figures.payment", { amount: formatAed(n("amount_aed")), multiple: formatNumber(n("multiple_of_average")), average: formatAed(n("average_payment_aed")), days: days("days_ago") })}{" "}
          <span dir="ltr" lang="en">{s("counterparty")}</span>
        </>
      );
    case "Customer News":
      return (
        <>
          {t([`digest.figures.news.${s("tone")}`, "digest.figures.news.neutral"], { days: days("days_ago") })}{" "}
          <q dir="ltr" lang="en">{s("headline")}</q>
        </>
      );
  }
}
