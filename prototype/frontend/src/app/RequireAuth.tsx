import { useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, Outlet, useLocation, useNavigate } from "react-router";

import { ApiError, setSessionEndedHandler } from "@/lib/api";
import { CurrentUserContext, useMe } from "@/lib/auth";

/** Where the sign-in page sends the user back to, and why they were sent there. */
export type SignInState = { from?: string; reason?: "session_expired" | "signed_out" };

/** Every page but /login needs a session (AS-1.1). A session that ends mid-visit, on any
 *  request, returns the user to sign-in with a message (FR-007). */
export function RequireAuth() {
  const { t } = useTranslation();
  const me = useMe();
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const here = location.pathname + location.search;

  useEffect(() => {
    setSessionEndedHandler((code) => {
      queryClient.clear();
      const state: SignInState = { from: here, reason: code === "session_expired" ? "session_expired" : undefined };
      void navigate("/login", { replace: true, state });
    });
    return () => setSessionEndedHandler(null);
  }, [here, navigate, queryClient]);

  if (me.isPending) {
    return <p className="p-6 text-muted-foreground" role="status">{t("auth.loading")}</p>;
  }
  if (me.isError) {
    if (me.error instanceof ApiError && me.error.status === 401) {
      const state: SignInState = { from: here, reason: me.error.code === "session_expired" ? "session_expired" : undefined };
      return <Navigate to="/login" replace state={state} />;
    }
    return <p className="p-6 text-destructive" role="alert">{t("error.generic")}</p>;
  }
  return (
    <CurrentUserContext.Provider value={me.data}>
      <Outlet />
    </CurrentUserContext.Provider>
  );
}
