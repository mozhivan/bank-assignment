import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";

import { useCurrentUser } from "@/lib/auth";

/** The RM a Team Lead chose, kept in the address as `?rm=` so a reload keeps it (AS-1.4).
 *  Null for an RM. With `required`, the first RM in the team until one is chosen. */
export function useChosenRm({ required = false } = {}): string | null {
  const me = useCurrentUser();
  const [params] = useSearchParams();
  if (me.user.role !== "team_lead") return null;
  const chosen = me.team_members.find((m) => m.id === params.get("rm"))?.id ?? null;
  return chosen ?? (required ? (me.team_members[0]?.id ?? null) : null);
}

/** A Team Lead's choice of RM; draws nothing for an RM. Without `required`, "Whole team" is offered. */
export function RmPicker({ label, required = false }: { label: string; required?: boolean }) {
  const { t } = useTranslation();
  const me = useCurrentUser();
  const [params, setParams] = useSearchParams();
  const rmId = useChosenRm({ required });
  if (me.user.role !== "team_lead" || me.team_members.length === 0) return null;

  const choose = (id: string) => {
    const next = new URLSearchParams(params);
    if (id) next.set("rm", id);
    else next.delete("rm");
    setParams(next, { replace: true });
  };

  return (
    <label className="ms-auto flex items-center gap-2 text-sm max-sm:w-full">
      {label}
      <select className="h-10 rounded-md border bg-background px-2 max-sm:flex-1 md:h-9" value={rmId ?? ""} onChange={(e) => choose(e.target.value)}>
        {!required && <option value="">{t("drafts.wholeTeam")}</option>}
        {me.team_members.map((member) => (
          <option key={member.id} value={member.id} translate="no">
            {member.display_name}
          </option>
        ))}
      </select>
    </label>
  );
}
