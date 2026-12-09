import { act, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it } from "vitest";

import { mockApi, type Routes } from "@/test/api";
import fx from "@/test/fixtures/followup.json";
import samples from "@/test/fixtures/followup-samples.json";
import { renderApp } from "@/test/render";

const AISHA = { id: fx.batch.owner_id, username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };
const customer = fx.customer;
const contact = customer.contacts[0];
const batch = fx.batch;

function asAisha(extra: Routes = {}): Routes {
  return {
    "GET /me": { body: { user: AISHA, team_members: [] } },
    "GET /customers": { body: fx.customers },
    [`GET /customers/${customer.id}`]: { body: customer },
    "GET /followup/samples": { body: samples },
    [`GET /drafts/${batch.batch_id}`]: { body: batch },
    ...extra,
  };
}

const LAYLA = { id: "u-3", username: "tl.layla", display_name: "Layla Nasser", role: "team_lead", team_id: "t-1" };
const reportPayload = batch.drafts[0].payload as { summary: string; risks: string[]; customer_needs: string[] };
const emailDraft = batch.drafts.find((d) => d.kind === "email")!;
const decided = (status: "approved" | "rejected") => ({
  ...batch,
  status,
  can_decide: false,
  drafts: batch.drafts.map((d) => ({ ...d, status, decided_at: "2026-12-09T10:15:00Z", decided_by: AISHA.id })),
});

/** A stand-in for Chrome's webkitSpeechRecognition: the test says what was heard. */
class FakeRecognition {
  static last: FakeRecognition | null = null;
  lang = "";
  continuous = false;
  interimResults = false;
  onresult: ((e: unknown) => void) | null = null;
  onend: (() => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  start() {
    FakeRecognition.last = this;
  }
  stop() {
    this.onend?.();
  }
  hear(text: string) {
    this.onresult?.({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: text } }] });
  }
}

afterEach(() => {
  delete (window as { webkitSpeechRecognition?: unknown }).webkitSpeechRecognition;
});

async function chooseMeeting() {
  const option = `${customer.trade_name} (${customer.code})`;
  await screen.findByRole("option", { name: option });
  await userEvent.selectOptions(screen.getByRole("combobox", { name: "Customer" }), option);
  await userEvent.click(await screen.findByRole("checkbox", { name: new RegExp(contact.name) }));
}

describe("Post-Meeting Follow-up", () => {
  it("AS-4.1: an RM picks a Customer and a Contact who attended, pastes the notes and gets the Drafts", async () => {
    const calls = mockApi(asAisha({ "POST /followup": { status: 201, body: batch } }));
    const { router } = renderApp("/follow-up");

    await chooseMeeting();
    await userEvent.clear(screen.getByLabelText("Meeting date"));
    await userEvent.type(screen.getByLabelText("Meeting date"), "2026-12-08");
    await userEvent.type(screen.getByRole("textbox", { name: "Meeting Notes" }), "Met Khalid. He wants a trade line.");
    await userEvent.click(screen.getByRole("button", { name: "Create Drafts" }));

    await waitFor(() => expect(router.state.location.pathname).toBe(`/drafts/${batch.batch_id}`));
    expect(calls).toContainEqual({
      method: "POST",
      path: "/followup",
      body: { customer_id: customer.id, contact_ids: [contact.id], meeting_date: "2026-12-08", notes: "Met Khalid. He wants a trade line." },
    });
    expect(await screen.findByRole("heading", { name: "Draft Call Report" })).toBeInTheDocument();
  });

  it("AS-4.1: an uploaded .vtt transcript becomes notes the RM can check and edit before submitting", async () => {
    const calls = mockApi(asAisha({ "POST /followup/upload": { body: { filename: "meeting.vtt", format: "vtt", notes: "Khalid wants a trade line." } } }));
    renderApp("/follow-up");

    await chooseMeeting();
    await userEvent.click(screen.getByRole("tab", { name: "Upload" }));
    await userEvent.upload(screen.getByLabelText("Transcript file"), new File(["WEBVTT\n\n00:00.000 --> 00:01.000\nKhalid wants a trade line."], "meeting.vtt", { type: "text/vtt" }));

    expect(await screen.findByText("Loaded meeting.vtt. Check the text below before you submit.")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Meeting Notes" })).toHaveValue("Khalid wants a trade line.");
    expect(calls.find((c) => c.path === "/followup/upload")?.body).toBeInstanceOf(FormData);
  });

  it("AS-4.1: an upload over 800 KB is refused before it is sent (FR-031)", async () => {
    const calls = mockApi(asAisha());
    renderApp("/follow-up");

    await chooseMeeting();
    await userEvent.click(screen.getByRole("tab", { name: "Upload" }));
    await userEvent.upload(screen.getByLabelText("Transcript file"), new File(["x".repeat(800 * 1024 + 1)], "big.txt", { type: "text/plain" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("The file is larger than 800 KB.");
    expect(calls.some((c) => c.path === "/followup/upload")).toBe(false);
  });

  it("NFR-008: the Dictate tab is hidden in a browser without speech recognition", async () => {
    mockApi(asAisha());
    renderApp("/follow-up");

    await screen.findByRole("tab", { name: "Paste" });
    expect(screen.getByRole("tab", { name: "Upload" })).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Dictate" })).not.toBeInTheDocument();
  });

  it("AS-4.1: dictated phrases land in the notes as editable text", async () => {
    (window as { webkitSpeechRecognition?: unknown }).webkitSpeechRecognition = FakeRecognition;
    mockApi(asAisha());
    renderApp("/follow-up");

    await userEvent.click(await screen.findByRole("tab", { name: "Dictate" }));
    await userEvent.click(screen.getByRole("button", { name: "Start dictating" }));
    expect(screen.getByText("Listening…")).toBeInTheDocument();
    act(() => FakeRecognition.last!.hear("Met Khalid at his office."));
    act(() => FakeRecognition.last!.hear("He wants a trade line."));
    await userEvent.click(screen.getByRole("button", { name: "Stop" }));

    const notes = screen.getByRole("textbox", { name: "Meeting Notes" });
    expect(notes).toHaveValue("Met Khalid at his office.\nHe wants a trade line.");
    await userEvent.type(notes, " Corrected.");
    expect(notes).toHaveValue("Met Khalid at his office.\nHe wants a trade line. Corrected.");
    expect(FakeRecognition.last!.lang).toBe("en-GB");
  });

  it("AS-4.2: the Drafts show the Call Report, the Tasks with owner and due date, and the email to the Contact", async () => {
    mockApi(asAisha());
    renderApp(`/drafts/${batch.batch_id}`);

    expect(await screen.findByLabelText("Summary")).toHaveValue(reportPayload.summary);
    expect(screen.getByLabelText("Customer needs")).toHaveValue(reportPayload.customer_needs.join("\n"));
    expect(screen.getByLabelText("Letters of Credit (RD-06)")).toHaveValue("Import LCs for the new suppliers in Vietnam and Thailand, under a new trade line");
    expect(screen.getByLabelText("Risks")).toHaveValue(reportPayload.risks.join("\n"));
    expect(screen.getByLabelText("Task 1")).toHaveValue("Send the LC product sheet and pricing");
    expect(screen.getByLabelText("Task 1 due date")).toHaveValue("2026-12-10");
    expect(screen.getAllByText((_, el) => el?.tagName === "P" && el.textContent === "From the notes: by Thursday")).toHaveLength(1);
    expect(screen.getAllByText("Owner: Aisha Al Mansoori")).toHaveLength(2);
    expect(await screen.findByRole("combobox", { name: "To" })).toHaveDisplayValue(contact.name);
    expect(screen.getByLabelText("Subject")).toHaveValue((emailDraft.payload as { subject: string }).subject);
    expect(screen.getByText("Awaiting decision")).toBeInTheDocument();
  });

  it("AS-4.4: the RM edits a field and approves; only the change is sent, and the email reaches the Outbox (FR-045)", async () => {
    const calls = mockApi(asAisha({
      [`POST /drafts/${batch.batch_id}/approve`]: { body: decided("approved") },
      "GET /outbox": { body: { emails: [{ id: "e-1", batch_id: batch.batch_id, rm_id: AISHA.id, customer_id: customer.id, to_name: contact.name, to_email: contact.email, subject: "LCs, as discussed", body: "Dear Khalid,", approved_at: "2026-12-09T10:15:00Z" }] } },
    }));
    renderApp(`/drafts/${batch.batch_id}`);

    const subject = await screen.findByLabelText("Subject");
    await userEvent.clear(subject);
    await userEvent.type(subject, "LCs, as discussed");
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));

    expect(await screen.findByText(/^Approved by Aisha Al Mansoori, 9 December 2026/)).toBeInTheDocument();
    expect(calls.find((c) => c.method === "POST" && c.path.endsWith("/approve"))?.body).toEqual({
      edits: [{ draft_id: emailDraft.id, changes: { subject: "LCs, as discussed" } }],
    });
    expect(screen.getByLabelText("Subject")).toHaveAttribute("readonly");
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();

    await userEvent.click(within(screen.getByText(/^Approved by /)).getByRole("link", { name: "Outbox" }));
    const email = await screen.findByRole("article", { name: "LCs, as discussed" });
    expect(email).toHaveTextContent(`To: ${contact.name} <${contact.email}>`);
    expect(email).toHaveTextContent("Approved 9 December 2026");
    expect(email).toHaveTextContent("Dear Khalid,");
  });

  it("AS-4.5: rejecting asks for confirmation, then writes nothing and marks the Drafts Rejected", async () => {
    const calls = mockApi(asAisha({ [`POST /drafts/${batch.batch_id}/reject`]: { body: decided("rejected") } }));
    renderApp(`/drafts/${batch.batch_id}`);

    await userEvent.click(await screen.findByRole("button", { name: "Reject" }));
    expect(calls.some((c) => c.method === "POST")).toBe(false);
    await userEvent.click(within(screen.getByRole("group", { name: "Confirm rejection" })).getByRole("button", { name: "Reject Drafts" }));

    expect(await screen.findByText(/^Rejected by Aisha Al Mansoori, .*Nothing was written to the CRM or the outbox\./)).toBeInTheDocument();
    expect(calls.filter((c) => c.method === "POST").map((c) => c.path)).toEqual([`/drafts/${batch.batch_id}/reject`]);
    expect(screen.getByText("Rejected")).toBeInTheDocument();
  });

  it("AS-4.6: pending Drafts are listed when the RM comes back, still awaiting a decision", async () => {
    const { drafts: _drafts, ...summary } = batch;
    mockApi(asAisha({ "GET /drafts": ({ url }) => ({ body: { batches: url.searchParams.get("status") === "pending" ? [summary] : [] } }) }));
    renderApp("/drafts");

    const list = await screen.findByRole("list", { name: "Drafts awaiting a decision" });
    await userEvent.click(within(list).getByRole("link", { name: customer.trade_name }));
    expect(await screen.findByRole("button", { name: "Approve" })).toBeEnabled();
    expect(screen.getByText("Awaiting decision")).toBeInTheDocument();
  });

  it("AS-4.8: a Team Lead reads an RM's pending Drafts but can't edit, approve or reject them", async () => {
    mockApi({
      "GET /me": { body: { user: LAYLA, team_members: [{ ...AISHA, role: "rm" }] } },
      [`GET /customers/${customer.id}`]: { body: customer },
      [`GET /drafts/${batch.batch_id}`]: { body: { ...batch, can_decide: false } },
    });
    renderApp(`/drafts/${batch.batch_id}`);

    expect(await screen.findByText("You can read these Drafts. Only Aisha Al Mansoori can approve or reject them.")).toBeInTheDocument();
    expect(screen.getByLabelText("Summary")).toHaveAttribute("readonly");
    expect(screen.getByLabelText("Task 1 due date")).toHaveAttribute("readonly");
    expect(screen.getByRole("combobox", { name: "To" })).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reject" })).not.toBeInTheDocument();
  });

  it("AS-4.8: a Team Lead is not offered a new Follow-up run", async () => {
    mockApi({ "GET /me": { body: { user: LAYLA, team_members: [] } } });
    renderApp("/follow-up");

    expect(await screen.findByText(/Only an RM records a meeting/)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Create Drafts" })).not.toBeInTheDocument();
  });

  it("AS-5.1: the reasoning trace opens from the Drafts", async () => {
    mockApi(asAisha({ [`GET /traces/${batch.trace_id}`]: { body: { trace_id: batch.trace_id, kind: "followup", started_at: batch.created_at, duration_ms: 5, steps: [] } } }));
    renderApp(`/drafts/${batch.batch_id}`);

    await userEvent.click(await screen.findByRole("button", { name: "Show reasoning trace" }));
    expect(await screen.findByRole("dialog", { name: "Reasoning trace" })).toHaveTextContent(batch.trace_id!);
  });
});
