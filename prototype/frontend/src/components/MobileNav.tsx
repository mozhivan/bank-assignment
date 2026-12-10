import { Activity, Check, ChevronDown, Menu } from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink, useLocation } from "react-router";

import { NAV_ITEMS } from "@/app/nav";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { TELEMETRY_URL } from "@/lib/telemetry";
import { cn } from "@/lib/utils";

/** The page menu below `md` (NFR-008, ticket 51): one button naming the current page opens the
 *  six pages and the telemetry link. Radix gives it arrow keys, Escape and focus return. */
export function MobileNav() {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const current = NAV_ITEMS.find((item) => pathname === item.to || pathname.startsWith(`${item.to}/`));

  return (
    <div className="pb-2 md:hidden">
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline" className="h-10 w-full justify-start" aria-label={current ? t("nav.menu", { page: t(current.key) }) : undefined}>
            <Menu aria-hidden="true" />
            <span className="truncate">{current ? t(current.key) : t("nav.label")}</span>
            <ChevronDown className="ms-auto" aria-hidden="true" />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="start" className="w-(--radix-dropdown-menu-trigger-width)">
          {NAV_ITEMS.map((item) => {
            const isCurrent = item === current;
            return (
              <DropdownMenuItem key={item.to} asChild>
                <NavLink to={item.to} aria-current={isCurrent ? "page" : undefined} className={cn("min-h-10", isCurrent && "font-medium text-primary")}>
                  {t(item.key)}
                  {isCurrent && <Check className="ms-auto" aria-hidden="true" />}
                </NavLink>
              </DropdownMenuItem>
            );
          })}
          <DropdownMenuSeparator />
          <DropdownMenuItem asChild>
            <a href={TELEMETRY_URL} target="_blank" rel="noreferrer" className="min-h-10">
              <Activity aria-hidden="true" />
              {t("nav.telemetry")}
            </a>
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}
