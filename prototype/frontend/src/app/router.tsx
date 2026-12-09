import { createBrowserRouter, Navigate, type RouteObject } from "react-router";

import { AppShell } from "@/app/AppShell";
import { RequireAuth } from "@/app/RequireAuth";
import { DigestPage } from "@/routes/DigestPage";
import { DraftReviewPage } from "@/routes/DraftReviewPage";
import { DraftsPage } from "@/routes/DraftsPage";
import { FollowUpPage } from "@/routes/FollowUpPage";
import { KnowledgeBasePage } from "@/routes/KnowledgeBasePage";
import { LoginPage } from "@/routes/LoginPage";
import { OutboxPage } from "@/routes/OutboxPage";
import { QaPage } from "@/routes/QaPage";

// Routes from plan §8.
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
          { path: "/knowledge", element: <KnowledgeBasePage /> },
          { path: "*", element: <Navigate to="/digest" replace /> },
        ],
      },
    ],
  },
];

export const router = createBrowserRouter(routes);
