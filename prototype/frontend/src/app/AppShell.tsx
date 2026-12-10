import { Activity } from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet } from "react-router";

import { NAV_ITEMS } from "@/app/nav";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { MobileNav } from "@/components/MobileNav";
import { QaConversationProvider } from "@/components/qa/conversation";
import { QaWidget } from "@/components/qa/QaWidget";
import { SyntheticBadge } from "@/components/SyntheticBadge";
import { UserMenu } from "@/components/UserMenu";
import { TELEMETRY_URL } from "@/lib/telemetry";
import { cn } from "@/lib/utils";

/** Layout uses logical utilities (ms-*, ps-*, start-*) only, so it mirrors in Arabic (FR-110). The
 *  Q&A conversation lives here, so the Q&A page and the corner widget share it (FR-020). */
export function AppShell() {
  const { t } = useTranslation();
  return (
    <QaConversationProvider>
      <div className="flex min-h-screen flex-col">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:absolute focus:start-2 focus:top-2 focus:z-50 focus:rounded focus:bg-background focus:px-3 focus:py-2"
        >
          {t("app.skipToContent")}
        </a>
        <header className="border-b bg-background">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-2 px-4 py-3 sm:gap-4">
            <NavLink to="/digest" className="flex min-h-10 shrink-0 items-center gap-3">
              <img src="/brand/cbd-logo.svg" alt={t("app.bank")} className="h-8 w-auto sm:h-9" />
              <span className="hidden text-lg font-semibold text-brand-dark sm:inline">{t("app.name")}</span>
            </NavLink>
            {/* NFR-007: the full text at every width; on a phone it wraps to its own line (ticket 54). */}
            <div className="max-md:order-last max-md:basis-full">
              <SyntheticBadge />
            </div>
            <div className="ms-auto flex items-center gap-1 sm:gap-2">
              {/* On a phone the telemetry link moves into the page menu (MobileNav). */}
              <a
                href={TELEMETRY_URL}
                target="_blank"
                rel="noreferrer"
                className="hidden min-h-10 items-center gap-1 px-1 text-sm text-muted-foreground hover:text-foreground md:inline-flex"
                aria-label={t("nav.telemetry")}
              >
                <Activity className="size-4" aria-hidden="true" />
                <span className="hidden lg:inline">{t("nav.telemetry")}</span>
              </a>
              <LanguageSwitch />
              <UserMenu />
            </div>
          </div>
          <nav aria-label={t("nav.label")} className="mx-auto max-w-7xl px-4">
            {/* Below md the tabs collapse into one menu button (MobileNav). */}
            <MobileNav />
            <ul className="hidden gap-1 overflow-x-auto md:flex">
              {NAV_ITEMS.map((item) => (
                <li key={item.to}>
                  <NavLink
                    to={item.to}
                    className={({ isActive }) =>
                      cn(
                        "inline-block border-b-2 px-3 py-2 text-sm whitespace-nowrap",
                        isActive
                          ? "border-primary font-medium text-primary"
                          : "border-transparent text-muted-foreground hover:text-foreground",
                      )
                    }
                  >
                    {t(item.key)}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </header>
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 pt-4 pb-24 sm:pt-6">
          <Outlet />
        </main>
        <QaWidget />
      </div>
    </QaConversationProvider>
  );
}
