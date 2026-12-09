import { useTranslation } from "react-i18next";

import type { DraftStatus } from "@/lib/followup";
import { cn } from "@/lib/utils";

const STYLE: Record<DraftStatus, string> = {
  pending: "bg-amber-50 text-amber-900 border-amber-300",
  approved: "bg-emerald-50 text-emerald-800 border-emerald-300",
  rejected: "bg-slate-100 text-slate-700 border-slate-300",
};

export function DraftStatusBadge({ status, large = false }: { status: DraftStatus; large?: boolean }) {
  const { t } = useTranslation();
  return (
    <span className={cn("rounded-full border font-medium", large ? "px-2.5 py-0.5 text-sm" : "px-2 py-0.5 text-xs", STYLE[status])} role={large ? "status" : undefined}>
      {t(`drafts.status.${status}`)}
    </span>
  );
}
