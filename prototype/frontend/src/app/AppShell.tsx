import { Activity } from "lucide-react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet } from "react-router";

import { LanguageSwitch } from "@/components/LanguageSwitch";
import { QaConversationProvider } from "@/components/qa/conversation";
import { QaWidget } from "@/components/qa/QaWidget";
import { SyntheticBadge } from "@/components/SyntheticBadge";
import { UserMenu } from "@/components/UserMenu";
import { TELEMETRY_URL } from "@/lib/telemetry";
import { cn } from "@/lib/utils";

export const NAV_ITEMS = [
  { to: "/digest", key: "nav.digest" },
  { to: "/qa", key: "nav.qa" },
  { to: "/follow-up", key: "nav.followUp" },
  { to: "/drafts", key: "nav.drafts" },
  { to: "/outbox", key: "nav.outbox" },
  { to: "/knowledge", key: "nav.knowledge" },
] as const;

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
          <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3">
            <NavLink to="/digest" className="flex items-center gap-3">
              <img src="/brand/cbd-logo.svg" alt={t("app.bank")} className="h-9 w-auto" />
              <span className="text-lg font-semibold text-brand-dark">{t("app.name")}</span>
            </NavLink>
            <SyntheticBadge />
            <div className="ms-auto flex items-center gap-2">
              <a
                href={TELEMETRY_URL}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
              >
                <Activity className="size-4" aria-hidden="true" />
                {t("nav.telemetry")}
              </a>
              <LanguageSwitch />
              <UserMenu />
            </div>
          </div>
          <nav aria-label={t("nav.label")} className="mx-auto max-w-7xl px-4">
            <ul className="flex gap-1 overflow-x-auto">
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
        <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
          <Outlet />
        </main>
        <QaWidget />
      </div>
    </QaConversationProvider>
  );
}
