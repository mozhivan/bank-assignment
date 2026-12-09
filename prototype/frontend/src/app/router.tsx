import { createBrowserRouter, Navigate } from "react-router";

import { AppShell, NAV_ITEMS } from "@/app/AppShell";
import { LoginPage } from "@/routes/LoginPage";
import { PlaceholderPage } from "@/routes/PlaceholderPage";

// Routes from plan §8. Each page replaces its placeholder in its own task.
export const router = createBrowserRouter([
  { path: "/login", element: <LoginPage /> },
  {
    element: <AppShell />,
    children: [
      { index: true, element: <Navigate to="/digest" replace /> },
      ...NAV_ITEMS.map((item) => ({ path: item.to, element: <PlaceholderPage titleKey={item.key} /> })),
      { path: "*", element: <Navigate to="/digest" replace /> },
    ],
  },
]);
