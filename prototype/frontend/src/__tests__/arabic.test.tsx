import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import i18n, { STORAGE_KEY } from "@/i18n";
import ar from "@/i18n/ar.json";
import en from "@/i18n/en.json";
import { answerEvents, apiError, mockApi, sse, type Routes, type SseEvent } from "@/test/api";
import digest from "@/test/fixtures/digest-aisha.json";
import fx from "@/test/fixtures/followup.json";
import samples from "@/test/fixtures/followup-samples.json";
import kb from "@/test/fixtures/kb.json";
import answers from "@/test/fixtures/qa-answers.json";
import catalogue from "@/test/fixtures/qa-catalogue.json";
import trace from "@/test/fixtures/trace-qa.json";
import { directionOf, untranslated } from "@/test/language";
import { renderApp } from "@/test/render";

const AISHA = { id: fx.batch.owner_id, username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };
const LAYLA = { id: "u-3", username: "tl.layla", display_name: "Layla Nasser", role: "team_lead", team_id: "t-1" };
const OMAR = { id: "u-2", username: "rm.omar", display_name: "Omar Haddad", role: "rm" };
const NAMES = [AISHA.display_name, LAYLA.display_name, OMAR.display_name];
const pq01: SseEvent[] = answerEvents(answers["PQ-01"].text, answers["PQ-01"].rest as SseEvent[]);
const { drafts: _drafts, ...batchSummary } = fx.batch;
const outboxEmail = { id: "e-1", batch_id: fx.batch.batch_id, rm_id: AISHA.id, customer_id: fx.customer.id, to_name: "Khalid Menon", to_email: "khalid@example.com", subject: "LCs", body: "Dear Khalid,", approved_at: "2026-12-09T10:15:00Z" };

const backend = (user: typeof AISHA | typeof LAYLA, members: object[] = []): Routes => ({
  "GET /me": { body: { user, team_members: members } },
  "GET /auth/config": { body: { demo_quick_signin: true, demo_identities: [AISHA, OMAR, LAYLA] } },
  "GET /digest": { body: digest },
  [`GET /traces/${digest.trace_id}`]: { body: { ...trace, trace_id: digest.trace_id } },
  "GET /qa/questions": { body: catalogue },
  "POST /qa/ask": () => ({ stream: sse(pq01) }),
  [`GET /qa/passages/${answers.passage.passage_id}`]: { body: answers.passage },
  "GET /customers": { body: fx.customers },
  [`GET /customers/${fx.customer.id}`]: { body: fx.customer },
  "GET /followup/samples": { body: samples },
  "GET /drafts": { body: { batches: [batchSummary] } },
  [`GET /drafts/${fx.batch.batch_id}`]: { body: user.role === "rm" ? fx.batch : { ...fx.batch, can_decide: false } },
  "GET /outbox": { body: { emails: [outboxEmail] } },
  "GET /kb/documents": { body: user.role === "rm" ? kb.rm : kb.lead },
  "GET /kb/ingestion-runs": { body: kb.runs },
});

/** Every key path, with i18next's plural endings folded into one key. */
function keys(tree: object, prefix = ""): string[] {
  return Object.entries(tree).flatMap(([k, v]) =>
    typeof v === "object" ? keys(v, `${prefix}${k}.`) : [`${prefix}${k.replace(/_(zero|one|two|few|many|other)$/, "")}`],
  );
}

async function inArabic(path: string, routes: Routes) {
  await i18n.changeLanguage("ar");
  mockApi(routes);
  return renderApp(path);
}

const expectTranslated = (data: string[] = []) => expect(untranslated(document.body, [...NAMES, ...data]), "untranslated").toEqual([]);

describe("Arabic interface", () => {
  it("FR-110: every interface string exists in both English and Arabic", () => {
    expect([...new Set(keys(ar))].sort()).toEqual([...new Set(keys(en))].sort());
  });

  it("AS-7.1: the sign-in page is in Arabic and right to left", async () => {
    await inArabic("/login", { ...backend(AISHA), "GET /me": apiError(401, "unauthenticated") });

    await screen.findByRole("region", { name: /للعرض التجريبي فقط/ });
    expect(document.documentElement).toHaveAttribute("dir", "rtl");
    expect(document.documentElement).toHaveAttribute("lang", "ar");
    expectTranslated();
  });

  it("AS-7.1, AS-7.2: the Daily Digest and its trace are in Arabic; reasons and figures from data stay left to right", async () => {
    await inArabic("/digest", backend(AISHA));

    const first = (await screen.findAllByRole("article"))[0];
    expectTranslated();
    expect(directionOf(within(first).getByText(digest.entries[0].reason!))).toBe("ltr");
    await userEvent.click(within(first).getByRole("button", { name: "عرض مسار الاستدلال" }));
    await screen.findByRole("list", { name: "الخطوات" });
    const tool = screen.getAllByRole("listitem").find((s) => s.getAttribute("data-kind") === "tool")!;
    await userEvent.click(within(tool).getByText("المدخلات والمخرجات والتفاصيل"));
    expectTranslated();
  });

  it("AS-7.1, AS-7.2: Q&A is in Arabic; the answer and its passage stay English, left to right (FR-111)", async () => {
    await inArabic("/qa", backend(AISHA));

    await userEvent.click(await screen.findByRole("button", { name: catalogue.topics[0].topic_ar }));
    await userEvent.click(screen.getByRole("button", { name: catalogue.topics[0].questions[0].label_ar }));
    await screen.findByRole("list", { name: "أسئلة المتابعة" });
    const answer = screen.getByRole("region", { name: "الإجابة" });
    expect(directionOf(within(answer).getByText(/The maximum unsecured overdraft limit/))).toBe("ltr");
    await userEvent.click(within(answer).getAllByRole("button")[0]);
    await waitFor(() => expect(screen.getByRole("dialog").querySelector("mark")).not.toBeNull());
    expectTranslated();
  });

  it("AS-7.1, AS-7.2: Follow-up, Drafts and Outbox are in Arabic; the Drafts' text stays left to right", async () => {
    vi.stubGlobal("webkitSpeechRecognition", class {});
    await inArabic("/follow-up", backend(AISHA));
    await screen.findByRole("option", { name: new RegExp(fx.customer.trade_name) });
    await userEvent.selectOptions(screen.getByRole("combobox"), screen.getByRole("option", { name: new RegExp(fx.customer.trade_name) }));
    await screen.findByRole("checkbox");
    expectTranslated();
    vi.unstubAllGlobals();

    await inArabic(`/drafts/${fx.batch.batch_id}`, backend(AISHA));
    const summary = await screen.findByLabelText("الملخص");
    expect(directionOf(summary)).toBe("ltr");
    expectTranslated(["Khalid Menon"]);

    await inArabic("/drafts", backend(LAYLA, [{ ...AISHA, role: "rm" }, OMAR]));
    await screen.findByRole("list", { name: "مسودات بانتظار القرار" });
    expectTranslated();

    await inArabic("/outbox", backend(AISHA));
    expect(directionOf(await screen.findByText("Dear Khalid,"))).toBe("ltr");
    expectTranslated();
  });

  it("AS-7.1: the Knowledge Base is in Arabic; Reference Document titles stay English, left to right (FR-111)", async () => {
    await inArabic("/knowledge", backend(AISHA));

    await screen.findByRole("table", { name: "المستندات المرجعية" });
    expect(directionOf(screen.getAllByText("SME Overdraft Policy")[0])).toBe("ltr");
    expectTranslated();
  });

  it("FR-110: the Knowledge Base shows each document type in Arabic (ticket 46)", async () => {
    await inArabic("/knowledge", backend(AISHA));

    const table = await screen.findByRole("table", { name: "المستندات المرجعية" });
    const row = within(table).getAllByRole("row").find((r) => r.textContent?.includes("RD-02"))!;
    expect(row).toHaveTextContent("سياسة");
    expect(within(table).queryByText("Policy", { exact: true })).not.toBeInTheDocument();
  });

  it("AS-7.1: menus, tabs and popovers follow the reading direction", async () => {
    await inArabic("/follow-up", backend(AISHA));

    const tablist = await screen.findByRole("tablist");
    expect(directionOf(tablist)).toBe("rtl");
    await userEvent.click(screen.getByRole("button", { name: "قائمة المستخدم" }));
    expect(directionOf(await screen.findByRole("menu"))).toBe("rtl");
  });

  it("AS-7.3: the language choice is kept across a reload, and English is the default", async () => {
    mockApi(backend(AISHA));
    renderApp("/digest");
    await userEvent.click(await screen.findByRole("button", { name: /العربية/ }));

    expect(localStorage.getItem(STORAGE_KEY)).toBe("ar");
    expect(document.documentElement).toHaveAttribute("dir", "rtl");

    vi.resetModules();
    expect((await import("@/i18n")).default.language).toBe("ar");

    localStorage.clear();
    vi.resetModules();
    expect((await import("@/i18n")).default.language).toBe("en");
  });
});
