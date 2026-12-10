import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { mockApi, type Routes } from "@/test/api";
import digest from "@/test/fixtures/digest-aisha.json";
import { renderApp } from "@/test/render";

const AISHA = { id: digest.rm.id, username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };

function asAisha(extra: Routes = {}): Routes {
  return { "GET /me": { body: { user: AISHA, team_members: [] } }, "GET /digest": { body: digest }, ...extra };
}

const entries = () => within(screen.getByRole("list", { name: "Customers to contact today" })).getAllByRole("article");

describe("Daily Digest page", () => {
  it("AS-2.1: an RM sees their Customers with Alerts, in the ranked order", async () => {
    mockApi(asAisha());
    renderApp("/digest");

    await screen.findByRole("list", { name: "Customers to contact today" });
    expect(entries().map((e) => within(e).getByRole("heading").textContent)).toEqual([
      expect.stringContaining("Al Noor Building Materials Trading"),
      expect.stringContaining(digest.entries[1].customer.trade_name),
      expect.stringContaining(digest.entries[2].customer.trade_name),
      expect.stringContaining(digest.entries[3].customer.trade_name),
    ]);
  });

  it("ticket 50: the ranked list is two columns on wide screens and one below, in rank order", async () => {
    mockApi(asAisha());
    renderApp("/digest");

    const list = await screen.findByRole("list", { name: "Customers to contact today" });
    expect(list.tagName).toBe("OL");
    expect(list).toHaveClass("grid", "items-start", "lg:grid-cols-2");
    expect(list).not.toHaveClass("sm:grid-cols-2", "md:grid-cols-2");
    expect(entries().map((e) => within(e).getByLabelText(/^Rank /).textContent)).toEqual(
      digest.entries.map((_, i) => String(i + 1)),
    );
  });

  it("AS-2.2: an entry shows each Alert with its type, severity and figures, the reason and the talking points", async () => {
    mockApi(asAisha());
    renderApp("/digest");

    await screen.findByRole("list", { name: "Customers to contact today" });
    const first = entries()[0];
    const alerts = within(within(first).getByRole("list", { name: "Alerts" })).getAllByRole("listitem");
    expect(alerts[0]).toHaveTextContent("Overdraft Limit Breach · High");
    expect(alerts[0]).toHaveTextContent("Utilisation 104%: AED 780,000 used of a AED 750,000 limit");
    expect(alerts[1]).toHaveTextContent("KYC Review Due · Medium");
    expect(alerts[1]).toHaveTextContent("KYC Review due 29 December 2026, in 20 days");
    expect(first).toHaveTextContent("The overdraft is at 104% of its AED 750,000 limit. The KYC Review is due in 20 days.");
    expect(within(entries()[2]).getByRole("list", { name: "Alerts" })).toHaveTextContent(
      "Facility Expiry · HighTrade finance Facility of AED 1,500,000 expires 21 December 2026, in 12 days",
    );
    expect(within(within(first).getByRole("list", { name: "Talking points" })).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "Agree how to bring the overdraft back within its limit",
      "Ask for the documents the KYC Review needs",
    ]);
  });

  it("AS-2.5: Customers without Alerts aren't listed, and a line counts them (FR-016)", async () => {
    mockApi(asAisha());
    renderApp("/digest");

    expect(await screen.findByText("5 of the 12 Customers in the Portfolio need no action today.")).toBeInTheDocument();
    await screen.findByRole("list", { name: "Customers to contact today" });
    expect(entries()).toHaveLength(digest.entries.length);
  });

  it("an entry whose reason couldn't be written still shows its Alerts and figures", async () => {
    mockApi(asAisha());
    renderApp("/digest");

    await screen.findByRole("list", { name: "Customers to contact today" });
    const last = entries()[3];
    expect(within(last).getByRole("list", { name: "Alerts" })).toHaveTextContent("Unusual Payment · Medium");
    expect(within(last).getByRole("note")).toHaveTextContent("The reason couldn't be written for this Customer.");
    expect(within(last).queryByRole("list", { name: "Talking points" })).not.toBeInTheDocument();
  });

  it("AS-2.2: a Customer News Alert reads its tone and age for every tone the rules raise", async () => {
    const news = (tone: string, days_ago: number) => ({
      ...digest.entries[1],
      customer: { ...digest.entries[1].customer, id: `c-${tone}`, trade_name: `${tone} Co` },
      alerts: [{ ...digest.entries[1].alerts[0], figures: { tone, days_ago, headline: `${tone} headline` } }],
    });
    mockApi(asAisha({ "GET /digest": { body: { ...digest, entries: [news("adverse", 2), news("neutral", 1), news("positive", 5)] } } }));
    renderApp("/digest");

    await screen.findByRole("list", { name: "Customers to contact today" });
    expect(entries().map((e) => within(e).getByRole("list", { name: "Alerts" }).textContent)).toEqual([
      expect.stringContaining("Adverse news, 2 days ago: adverse headline"),
      expect.stringContaining("News, 1 day ago: neutral headline"),
      expect.stringContaining("Positive news, 5 days ago: positive headline"),
    ]);
  });

  it("AS-1.4: a Team Lead switches between the RMs in their team", async () => {
    const LAYLA = { id: "u-3", username: "tl.layla", display_name: "Layla Nasser", role: "team_lead", team_id: "t-1" };
    const OMAR = { id: "u-2", username: "rm.omar", display_name: "Omar Haddad", role: "rm" };
    const omarsDigest = { ...digest, rm: { id: OMAR.id, display_name: OMAR.display_name }, entries: digest.entries.slice(0, 1), no_action_count: 9 };
    const calls = mockApi({
      "GET /me": { body: { user: LAYLA, team_members: [{ ...AISHA, role: "rm" }, OMAR] } },
      "GET /digest": ({ url }) => ({ body: url.searchParams.get("rm_id") === OMAR.id ? omarsDigest : digest }),
    });
    const { router } = renderApp("/digest");

    expect(await screen.findByText("5 of the 12 Customers in the Portfolio need no action today.")).toBeInTheDocument();
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Digest for" }), "Omar Haddad");

    expect(await screen.findByText("9 of the 12 Customers in the Portfolio need no action today.")).toBeInTheDocument();
    expect(entries()).toHaveLength(1);
    expect(router.state.location.search).toBe(`?rm=${OMAR.id}`);
    expect(calls.filter((c) => c.path === "/digest").map((c) => c.method)).toEqual(["GET", "GET"]);
  });
});
