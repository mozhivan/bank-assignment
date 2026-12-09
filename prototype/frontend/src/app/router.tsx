import { createBrowserRouter, Navigate, type RouteObject } from "react-router";

import { AppShell, NAV_ITEMS } from "@/app/AppShell";
import { RequireAuth } from "@/app/RequireAuth";
import { DigestPage } from "@/routes/DigestPage";
import { DraftReviewPage } from "@/routes/DraftReviewPage";
import { DraftsPage } from "@/routes/DraftsPage";
import { FollowUpPage } from "@/routes/FollowUpPage";
import { LoginPage } from "@/routes/LoginPage";
import { OutboxPage } from "@/routes/OutboxPage";
import { PlaceholderPage } from "@/routes/PlaceholderPage";
import { QaPage } from "@/routes/QaPage";

// Routes from plan §8. Each page replaces its placeholder in its own task.
export const routes: RouteObject[] = [
  { path: "/login", element: <LoginPage /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <AppShell />,
        children: [
          { index: true, element: <Navigate to="/digest" replace /> },
          { path: "/digest", element: <DigestPage /> },
          { path: "/qa", element: <QaPage /> },
          { path: "/follow-up", element: <FollowUpPage /> },
          { path: "/drafts", element: <DraftsPage /> },
          { path: "/drafts/:batchId", element: <DraftReviewPage /> },
          { path: "/outbox", element: <OutboxPage /> },
          ...NAV_ITEMS.filter((item) => !["/digest", "/qa", "/follow-up", "/drafts", "/outbox"].includes(item.to)).map((item) => ({
            path: item.to,
            element: <PlaceholderPage titleKey={item.key} />,
          })),
          { path: "*", element: <Navigate to="/digest" replace /> },
        ],
      },
    ],
  },
];

export const router = createBrowserRouter(routes);
