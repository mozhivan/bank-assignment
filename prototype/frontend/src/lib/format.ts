// Figures are data, so they keep Latin digits and English grouping in both languages; dates
// follow the interface language, with Latin digits too, so a date and its figures read alike.
import i18n from "@/i18n";

const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const aed = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

export const formatNumber = (value: number): string => number.format(value);
export const formatAed = (value: number): string => `AED ${aed.format(value)}`;

/** "21 December 2026" / "٢١ ديسمبر ٢٠٢٦" with Latin digits; `value` is an ISO date or date-time. */
export function formatDate(value: string): string {
  const locale = i18n.language === "ar" ? "ar-AE-u-nu-latn" : "en-GB";
  const date = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return new Intl.DateTimeFormat(locale, { day: "numeric", month: "long", year: "numeric" }).format(date);
}
