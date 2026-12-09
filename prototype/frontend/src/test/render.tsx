import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { createMemoryRouter, RouterProvider } from "react-router";

import { AppProviders } from "@/app/AppProviders";
import { routes } from "@/app/router";
import { createQueryClient } from "@/lib/queryClient";

/** The whole app at `path`, with a fresh query cache, as main.tsx mounts it. */
export function renderApp(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  const view = render(
    <AppProviders client={createQueryClient()}>
      <RouterProvider router={router} />
    </AppProviders>,
  );
  return { router, ...view };
}

/** One component with a fresh query cache, for parts that pages share. */
export function renderWithQueries(ui: ReactElement) {
  return render(<AppProviders client={createQueryClient()}>{ui}</AppProviders>);
}
