import { QueryClientProvider, type QueryClient } from "@tanstack/react-query";
import { Direction } from "radix-ui";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { LANGUAGES, type Language } from "@/i18n";

/** What every screen needs: the query cache, and the reading direction for Radix's menus, tabs
 *  and popovers, which take it from context rather than from <html dir> (FR-110). */
export function AppProviders({ client, children }: { client: QueryClient; children: ReactNode }) {
  const { i18n } = useTranslation();
  const dir = LANGUAGES[(i18n.language === "ar" ? "ar" : "en") as Language];
  return (
    <QueryClientProvider client={client}>
      <Direction.Provider dir={dir}>{children}</Direction.Provider>
    </QueryClientProvider>
  );
}
