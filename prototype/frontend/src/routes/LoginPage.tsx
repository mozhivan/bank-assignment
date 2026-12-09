import { CircleUser } from "lucide-react";
import { useId, useState, type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { Navigate, useLocation, useNavigate } from "react-router";

import type { SignInState } from "@/app/RequireAuth";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { SyntheticBadge } from "@/components/SyntheticBadge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ApiError } from "@/lib/api";
import { useAuthConfig, useMe, useSignIn, type Person } from "@/lib/auth";

/** Password sign-in (FR-001) and the "Demo only" quick sign-in panel (FR-006, AS-1.1 to AS-1.1d). */
export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const state = (useLocation().state ?? {}) as SignInState;
  const me = useMe();
  const config = useAuthConfig();
  const signIn = useSignIn();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const usernameId = useId();
  const passwordId = useId();
  const demoHeadingId = useId();

  if (me.isSuccess) return <Navigate to={state.from ?? "/digest"} replace />;

  const go = (request: { username: string; password?: string }) =>
    signIn.mutate(request, { onSuccess: () => void navigate(state.from ?? "/digest", { replace: true }) });

  const submit = (event: FormEvent) => {
    event.preventDefault();
    go({ username: username.trim(), password });
  };

  // One message whichever part was wrong (AS-1.1b); the server's own text is never shown.
  const failure = signIn.error
    ? signIn.error instanceof ApiError && signIn.error.code === "invalid_credentials"
      ? t("auth.wrongCredentials")
      : t("auth.failed")
    : null;
  const notice = !failure && state.reason ? t(state.reason === "session_expired" ? "auth.expired" : "auth.signedOut") : null;
  const demo = config.data?.demo_quick_signin ? config.data.demo_identities : [];

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-muted px-4 py-8">
      <div className="flex items-center gap-3">
        <SyntheticBadge />
        <LanguageSwitch />
      </div>
      <main className="w-full max-w-sm space-y-6">
        <form onSubmit={submit} className="space-y-4 rounded-lg border bg-background p-6 shadow-sm" noValidate>
          <img src="/brand/cbd-logo.svg" alt={t("app.bank")} className="h-10 w-auto" />
          <h1 className="text-xl font-semibold text-brand-dark">{t("auth.title")}</h1>
          {notice && (
            <p role="status" className="rounded-md bg-muted px-3 py-2 text-sm">
              {notice}
            </p>
          )}
          <div className="space-y-1">
            <label htmlFor={usernameId} className="text-sm font-medium">
              {t("auth.username")}
            </label>
            <Input
              id={usernameId}
              dir="ltr"
              autoComplete="username"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
            />
          </div>
          <div className="space-y-1">
            <label htmlFor={passwordId} className="text-sm font-medium">
              {t("auth.password")}
            </label>
            <Input
              id={passwordId}
              type="password"
              dir="ltr"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          {failure && (
            <p role="alert" className="text-sm text-destructive">
              {failure}
            </p>
          )}
          <Button type="submit" className="w-full" disabled={signIn.isPending || !username.trim() || !password}>
            {signIn.isPending ? t("auth.submitting") : t("auth.submit")}
          </Button>
        </form>

        {demo.length > 0 && (
          <section
            aria-labelledby={demoHeadingId}
            className="space-y-3 rounded-lg border border-dashed border-brand-lime bg-background p-4"
          >
            <h2 id={demoHeadingId} className="text-sm font-semibold">
              {t("auth.signInAs")} <span className="rounded bg-brand-lime/40 px-1.5 py-0.5 text-xs">{t("auth.demoOnly")}</span>
            </h2>
            <p className="text-xs text-muted-foreground">{t("auth.demoNote")}</p>
            <ul className="space-y-2">
              {demo.map((person: Person) => (
                <li key={person.id}>
                  <Button
                    variant="outline"
                    className="h-auto w-full justify-start py-2"
                    disabled={signIn.isPending}
                    onClick={() => go({ username: person.username })}
                  >
                    <CircleUser aria-hidden="true" />
                    <span className="flex flex-col items-start">
                      <span translate="no">{person.display_name}</span>
                      <span className="text-xs text-muted-foreground">{t(`auth.roles.${person.role}`)}</span>
                    </span>
                  </Button>
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
    </div>
  );
}
