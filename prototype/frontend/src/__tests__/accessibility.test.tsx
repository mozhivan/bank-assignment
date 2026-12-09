import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { answerEvents, apiError, mockApi, sse, type SseEvent } from "@/test/api";
import digest from "@/test/fixtures/digest-aisha.json";
import fx from "@/test/fixtures/followup.json";
import samples from "@/test/fixtures/followup-samples.json";
import answers from "@/test/fixtures/qa-answers.json";
import catalogue from "@/test/fixtures/qa-catalogue.json";
import trace from "@/test/fixtures/trace-qa.json";
import { renderApp } from "@/test/render";

const AISHA = { id: fx.batch.owner_id, username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };
const signedIn = { "GET /me": { body: { user: AISHA, team_members: [] } } };

/** Press Tab until `target` has focus, as a keyboard user would; fails if Tab never reaches it. */
async function tabTo(target: HTMLElement) {
  for (let i = 0; i < 80 && document.activeElement !== target; i++) await userEvent.tab();
  expect(document.activeElement, "reachable with Tab").toBe(target);
}

// WCAG 2.x relative luminance and contrast ratio.
const channel = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const luminance = (hex: string) => {
  const [r, g, b] = rgb(hex).map((v) => channel(v / 255));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a: string, b: string) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};
/** `fg` at `alpha` over `bg`, as Tailwind's `/10` opacity renders it. */
const over = (fg: string, alpha: number, bg: string) =>
  "#" + rgb(fg).map((v, i) => Math.round(alpha * v + (1 - alpha) * rgb(bg)[i]).toString(16).padStart(2, "0")).join("");
// Vitest runs from the frontend folder, here and in the test container.
const css = readFileSync(resolve(process.cwd(), "src/index.css"), "utf-8");
const theme = (name: string) => new RegExp(`--${name}:\\s*(#[0-9a-f]{6})`, "i").exec(css)![1];

describe("accessibility basics", () => {
  it("NFR-009: text colours in the theme meet WCAG AA contrast (4.5:1) on the backgrounds they're used on", () => {
    const [fg, bg, muted, mutedFg, primary, primaryFg, brandDark, lime, destructive] = [
      "foreground", "background", "muted", "muted-foreground", "primary", "primary-foreground", "brand-dark", "brand-lime", "destructive",
    ].map(theme);
    const pairs: [string, string, string][] = [
      ["body text", fg, bg],
      ["secondary text", mutedFg, bg],
      ["secondary text on muted panels", mutedFg, muted],
      ["links and selected navigation", primary, bg],
      ["primary buttons", primaryFg, primary],
      ["the RM's own chat messages", primaryFg, primary],
      ["citation markers", primary, over(primary, 0.1, bg)],
      ["headings", brandDark, bg],
      ["the synthetic-data badge", brandDark, over(lime, 0.25, bg)],
      ["MOCK and Demo only labels", fg, over(lime, 0.4, bg)],
      ["errors", destructive, bg],
    ];
    for (const [where, text, background] of pairs) expect(contrast(text, background), where).toBeGreaterThanOrEqual(4.5);
  });

  it("NFR-009: an RM signs in with the keyboard only", async () => {
    let signedInNow = false;
    mockApi({
      "GET /me": () => (signedInNow ? signedIn["GET /me"] : apiError(401, "unauthenticated")),
      "GET /auth/config": { body: { demo_quick_signin: false, demo_identities: [] } },
      "POST /auth/login": () => ((signedInNow = true), signedIn["GET /me"]),
      "GET /digest": { body: digest },
    });
    renderApp("/digest");

    await tabTo(await screen.findByLabelText("Username"));
    await userEvent.keyboard("rm.aisha");
    await userEvent.tab();
    expect(document.activeElement).toBe(screen.getByLabelText("Password"));
    await userEvent.keyboard("demo-password{Enter}");
    expect(await screen.findByRole("heading", { name: "Daily Digest" })).toBeInTheDocument();
  });

  it("NFR-009: the skip link is the first stop and moves focus past the navigation", async () => {
    mockApi({ ...signedIn, "GET /digest": { body: digest } });
    renderApp("/digest");
    await screen.findByRole("heading", { name: "Daily Digest" });

    await userEvent.tab();
    expect(document.activeElement).toHaveTextContent("Skip to content");
    expect(document.activeElement).toHaveAttribute("href", "#main");
  });

  it("NFR-009: the reasoning trace opens and closes from the keyboard, and focus returns to its button", async () => {
    mockApi({ ...signedIn, "GET /digest": { body: digest }, [`GET /traces/${digest.trace_id}`]: { body: { ...trace, trace_id: digest.trace_id } } });
    renderApp("/digest");

    const button = within((await screen.findAllByRole("article"))[0]).getByRole("button", { name: "Show reasoning trace" });
    await tabTo(button);
    await userEvent.keyboard("{Enter}");
    const dialog = await screen.findByRole("dialog", { name: "Reasoning trace" });
    expect(dialog.contains(document.activeElement)).toBe(true);
    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(document.activeElement).toBe(button);
  });

  it("NFR-009: an RM chooses a topic, asks a question and opens a citation with the keyboard only", async () => {
    mockApi({
      ...signedIn,
      "GET /qa/questions": { body: catalogue },
      "POST /qa/ask": () => ({ stream: sse(answerEvents(answers["PQ-01"].text, answers["PQ-01"].rest as SseEvent[])) }),
      [`GET /qa/passages/${answers.passage.passage_id}`]: { body: answers.passage },
    });
    renderApp("/qa");

    await tabTo(await screen.findByRole("button", { name: catalogue.topics[0].topic }));
    await userEvent.keyboard("{Enter}");
    expect(document.activeElement, "focus moves to the offered questions").toBe(screen.getByRole("button", { name: catalogue.topics[0].questions[0].question }));
    await userEvent.keyboard("{Enter}");
    await waitFor(() => expect(document.activeElement, "focus moves to the follow-ups").toBe(screen.getByRole("button", { name: /^What documents are needed/ })));
    const marker = await screen.findByRole("button", { name: /^Citation 1:/ });
    await tabTo(marker);
    await userEvent.keyboard("{Enter}");
    expect(await screen.findByRole("dialog", { name: "Cited passage" })).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(document.activeElement).toBe(marker);
  });

  it("NFR-009: an RM records a meeting and approves the Drafts with the keyboard only", async () => {
    const customer = fx.customer;
    const calls = mockApi({
      ...signedIn,
      "GET /customers": { body: fx.customers },
      [`GET /customers/${customer.id}`]: { body: customer },
      "GET /followup/samples": { body: samples },
      "POST /followup": { status: 201, body: fx.batch },
      [`GET /drafts/${fx.batch.batch_id}`]: { body: fx.batch },
      [`POST /drafts/${fx.batch.batch_id}/approve`]: { body: { ...fx.batch, status: "approved", can_decide: false } },
    });
    renderApp("/follow-up");

    const select = await screen.findByRole("combobox", { name: "Customer" });
    await screen.findByRole("option", { name: new RegExp(customer.trade_name) });
    await tabTo(select);
    // A focused native select is changed with the arrow keys in every browser; jsdom doesn't
    // implement that, so the option is chosen directly once Tab has reached the select.
    await userEvent.selectOptions(select, screen.getByRole("option", { name: new RegExp(customer.trade_name) }));
    await tabTo(await screen.findByRole("checkbox"));
    await userEvent.keyboard(" ");
    await tabTo(screen.getByRole("tab", { name: "Paste" }));
    await userEvent.keyboard("{ArrowRight}");
    expect(screen.getByRole("tab", { name: "Upload" })).toHaveFocus();
    await userEvent.keyboard("{ArrowLeft}{Enter}");
    await tabTo(screen.getByRole("button", { name: /^MN-1:/ }));
    await userEvent.keyboard("{Enter}");
    expect(screen.getByRole("textbox", { name: "Meeting Notes" })).toHaveValue(samples.samples[0].notes);
    await tabTo(screen.getByRole("button", { name: "Create Drafts" }));
    await userEvent.keyboard("{Enter}");

    await tabTo(await screen.findByRole("button", { name: "Approve" }));
    await userEvent.keyboard("{Enter}");
    await waitFor(() => expect(calls.some((c) => c.path.endsWith("/approve"))).toBe(true));
    expect(calls.find((c) => c.path === "/followup")?.body).toMatchObject({ customer_id: customer.id, contact_ids: [customer.contacts[0].id] });
  });
});
