// Figures are data, so they keep Latin digits and English grouping in both languages; dates
// follow the interface language, with Latin digits too, so a date and its figures read alike.
import i18n from "@/i18n";

const number = new Intl.NumberFormat("en-US", { maximumFractionDigits: 1 });
const aed = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });

export const formatNumber = (value: number): string => number.format(value);
export const formatAed = (value: number): string => `AED ${aed.format(value)}`;

/** The interface language's month names, with Latin digits in both languages. */
const dateLocale = () => (i18n.language === "ar" ? "ar-AE-u-nu-latn" : "en-GB");

/** "21 December 2026" / "21 ديسمبر 2026"; `value` is an ISO date or date-time. */
export function formatDate(value: string): string {
  const date = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return new Intl.DateTimeFormat(dateLocale(), { day: "numeric", month: "long", year: "numeric" }).format(date);
}

/** "9 December 2026, 18:00" in the interface language, Latin digits, local time. */
export function formatDateTime(value: string): string {
  return new Intl.DateTimeFormat(dateLocale(), { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }).format(new Date(value));
}

/** Today's date in the browser's time zone, as an ISO date for a date input. */
export function todayIso(): string {
  const now = new Date();
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10);
}
