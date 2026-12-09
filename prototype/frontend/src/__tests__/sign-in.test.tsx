import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { api } from "@/lib/api";
import { apiError, mockApi, type Routes } from "@/test/api";
import { renderApp } from "@/test/render";

const AISHA = { id: "u-1", username: "rm.aisha", display_name: "Aisha Rahman", role: "rm" };
const OMAR = { id: "u-2", username: "rm.omar", display_name: "Omar Haddad", role: "rm" };
const LAYLA = { id: "u-3", username: "tl.layla", display_name: "Layla Nasser", role: "team_lead" };
const CONFIG_ON = { demo_quick_signin: true, demo_identities: [AISHA, OMAR, LAYLA] };

const signedOut = { "GET /me": apiError(401, "unauthenticated"), "GET /auth/config": { body: CONFIG_ON } };
const meAs = (person: typeof AISHA) => ({ user: { ...person, team_id: "t-1" }, team_members: [] });

/** Signed out until a sign-in succeeds; /me then answers as that identity, as the session cookie would. */
function backend(extra: Routes = {}): Routes {
  let current: typeof AISHA | null = null;
  const signInAs = (person: typeof AISHA) => {
    current = person;
    return { body: meAs(person) };
  };
  return {
    ...signedOut,
    "GET /me": () => (current ? { body: meAs(current) } : apiError(401, "unauthenticated")),
    "POST /auth/login": ({ body }) => {
      const { username, password } = body as { username: string; password: string };
      return username === "rm.aisha" && password === "demo-password" ? signInAs(AISHA) : apiError(401, "invalid_credentials", "Wrong.");
    },
    "POST /auth/demo-login": ({ body }) => signInAs([AISHA, OMAR, LAYLA].find((p) => p.username === (body as { username: string }).username)!),
    ...extra,
  };
}

describe("sign-in", () => {
  it("AS-1.1: a signed-out user who opens a page sees the sign-in form and the Demo only panel", async () => {
    mockApi(signedOut);
    const { router } = renderApp("/qa");

    expect(await screen.findByLabelText("Username")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
    const panel = await screen.findByRole("region", { name: /Demo only/ });
    expect(within(panel).getAllByRole("button").map((b) => b.textContent)).toEqual([
      expect.stringContaining("Aisha Rahman"),
      expect.stringContaining("Omar Haddad"),
      expect.stringContaining("Layla Nasser"),
    ]);
  });

  it("AS-1.1a: the right username and password sign the user in and open the page they asked for", async () => {
    const calls = mockApi(backend());
    const { router } = renderApp("/qa");

    await userEvent.type(await screen.findByLabelText("Username"), "rm.aisha");
    await userEvent.type(screen.getByLabelText("Password"), "demo-password");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("heading", { name: "Policy & Product Q&A" })).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/qa");
    expect(screen.getByRole("button", { name: "User menu" })).toHaveTextContent("Aisha Rahman");
    expect(calls).toContainEqual({ method: "POST", path: "/auth/login", body: { username: "rm.aisha", password: "demo-password" } });
  });

  it("AS-1.1b: a wrong password keeps the user signed out with a message that doesn't say which part was wrong", async () => {
    mockApi(backend());
    const { router } = renderApp("/digest");

    await userEvent.type(await screen.findByLabelText("Username"), "rm.aisha");
    await userEvent.type(screen.getByLabelText("Password"), "not-it");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("The username or password is incorrect.");
    expect(router.state.location.pathname).toBe("/login");
  });

  it("AS-1.1c: choosing an identity in the Demo only panel signs in without a password", async () => {
    const calls = mockApi(backend());
    renderApp("/digest");

    const panel = await screen.findByRole("region", { name: /Demo only/ });
    await userEvent.click(within(panel).getByRole("button", { name: /Layla Nasser/ }));

    expect(await screen.findByRole("heading", { name: "Daily Digest" })).toBeInTheDocument();
    expect(calls).toContainEqual({ method: "POST", path: "/auth/demo-login", body: { username: "tl.layla" } });
    expect(calls.some((c) => c.path === "/auth/login")).toBe(false);
  });

  it("AS-1.1d: with quick sign-in switched off, the Demo only panel isn't shown", async () => {
    const calls = mockApi({ ...signedOut, "GET /auth/config": { body: { demo_quick_signin: false, demo_identities: [] } } });
    renderApp("/digest");

    expect(await screen.findByLabelText("Username")).toBeInTheDocument();
    await screen.findByRole("button", { name: "Sign in" });
    expect(calls.some((c) => c.path === "/auth/config")).toBe(true);
    expect(screen.queryByRole("region", { name: /Demo only/ })).not.toBeInTheDocument();
    expect(screen.queryByText("Demo only")).not.toBeInTheDocument();
  });

  it("AS-1.5: signing out ends the session and returns to the sign-in page", async () => {
    let signedIn = true;
    const calls = mockApi({
      ...signedOut,
      "GET /me": () => (signedIn ? { body: meAs(AISHA) } : apiError(401, "unauthenticated")),
      "POST /auth/logout": () => {
        signedIn = false;
        return { status: 204 };
      },
    });
    const { router } = renderApp("/digest");

    await userEvent.click(await screen.findByRole("button", { name: "User menu" }));
    await userEvent.click(await screen.findByRole("menuitem", { name: "Sign out" }));

    expect(await screen.findByLabelText("Username")).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
    expect(screen.getByText("You have signed out.")).toBeInTheDocument();
    expect(calls).toContainEqual({ method: "POST", path: "/auth/logout", body: null });
  });

  it("FR-007: a session that expires mid-visit returns the user to sign-in with a message", async () => {
    let expired = false;
    mockApi({
      ...signedOut,
      "GET /me": () => (expired ? apiError(401, "session_expired") : { body: meAs(AISHA) }),
      "POST /auth/logout": { status: 204 },
    });
    const { router } = renderApp("/digest");
    await screen.findByRole("heading", { name: "Daily Digest" });

    expired = true;
    await api("/me").catch(() => undefined); // the page's next request finds the session gone

    expect(await screen.findByText("Your session has ended. Sign in again.")).toBeInTheDocument();
    expect(router.state.location.pathname).toBe("/login");
  });
});
