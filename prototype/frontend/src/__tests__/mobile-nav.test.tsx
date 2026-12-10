// NFR-008, ticket 51: below md the six page tabs collapse into one menu button. The CSS that
// hides the tabs isn't loaded here, so these tests drive the menu itself.
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { mockApi } from "@/test/api";
import { renderApp } from "@/test/render";

const AISHA = { id: "u-1", username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };

function asAisha() {
  mockApi({
    "GET /me": { body: { user: AISHA, team_members: [] } },
    "GET /outbox": { body: { emails: [] } },
    "GET /drafts": { body: { batches: [] } },
  });
}

describe("the page menu on a phone", () => {
  it("NFR-008: names the current page and marks it in the list", async () => {
    asAisha();
    renderApp("/outbox");

    const trigger = await screen.findByRole("button", { name: "Pages, current page: Outbox" });
    await userEvent.click(trigger);

    const menu = await screen.findByRole("menu");
    const items = within(menu).getAllByRole("menuitem");
    expect(items.map((item) => item.textContent)).toEqual([
      "Daily Digest",
      "Policy & Product Q&A",
      "Post-Meeting Follow-up",
      "Drafts",
      "Outbox",
      "Knowledge Base",
      "Telemetry",
    ]);
    expect(within(menu).getByRole("menuitem", { name: "Outbox" })).toHaveAttribute("aria-current", "page");
    expect(within(menu).getByRole("menuitem", { name: "Drafts" })).not.toHaveAttribute("aria-current");
  });

  it("NFR-008: works by keyboard: Enter opens it, arrows move, Enter goes to the page", async () => {
    asAisha();
    const { router } = renderApp("/outbox");

    const trigger = await screen.findByRole("button", { name: "Pages, current page: Outbox" });
    trigger.focus();
    await userEvent.keyboard("{Enter}");
    const menu = await screen.findByRole("menu");
    await waitFor(() => expect(within(menu).getAllByRole("menuitem")[0]).toHaveFocus());

    await userEvent.keyboard("{ArrowDown}{ArrowDown}{ArrowDown}");
    expect(within(menu).getByRole("menuitem", { name: "Drafts" })).toHaveFocus();
    await userEvent.keyboard("{Enter}");

    await waitFor(() => expect(router.state.location.pathname).toBe("/drafts"));
    expect(await screen.findByRole("button", { name: "Pages, current page: Drafts" })).toBeInTheDocument();
  });

  it("NFR-008: Escape closes it and gives focus back to the button", async () => {
    asAisha();
    renderApp("/outbox");

    const trigger = await screen.findByRole("button", { name: "Pages, current page: Outbox" });
    await userEvent.click(trigger);
    await screen.findByRole("menu");
    await userEvent.keyboard("{Escape}");

    await waitFor(() => expect(screen.queryByRole("menu")).not.toBeInTheDocument());
    expect(trigger).toHaveFocus();
  });
});
