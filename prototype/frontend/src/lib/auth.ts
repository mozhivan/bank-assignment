// Sign-in, the session and who is signed in (US-1, FR-001, FR-006, FR-007), over /api/auth/* and /api/me.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext } from "react";

import { api, postJson } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";

export type Person = Schemas["Person"];
export type Role = Person["role"];
export type Me = Schemas["Me"];
export type AuthConfig = Schemas["AuthConfig"];

export const ME_KEY = ["me"] as const;

export function useMe() {
  return useQuery({ queryKey: ME_KEY, queryFn: () => api<Me>("/me") });
}

export function useAuthConfig() {
  return useQuery({ queryKey: ["auth-config"], queryFn: () => api<AuthConfig>("/auth/config") });
}

/** Both sign-in paths; on success the cache starts afresh with the new identity. */
export function useSignIn() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (request: { username: string; password?: string }) =>
      request.password === undefined
        ? postJson<Me>("/auth/demo-login", { username: request.username })
        : postJson<Me>("/auth/login", request),
    onSuccess: (me) => {
      queryClient.clear();
      queryClient.setQueryData(ME_KEY, me);
    },
  });
}

export function useSignOut() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => postJson<void>("/auth/logout"),
    onSettled: () => queryClient.clear(),
  });
}

/** Who is signed in, for any page inside the signed-in shell. */
export const CurrentUserContext = createContext<Me | null>(null);

export function useCurrentUser(): Me {
  const me = useContext(CurrentUserContext);
  if (me === null) throw new Error("useCurrentUser is only for pages inside RequireAuth.");
  return me;
}
