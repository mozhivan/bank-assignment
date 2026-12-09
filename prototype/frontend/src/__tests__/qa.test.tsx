import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { answerEvents, manualSse, mockApi, sse, type Routes, type SseEvent } from "@/test/api";
import answers from "@/test/fixtures/qa-answers.json";
import catalogue from "@/test/fixtures/qa-catalogue.json";
import { renderApp } from "@/test/render";

const AISHA = { id: "u-1", username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };

function asAisha(extra: Routes = {}): Routes {
  return { "GET /me": { body: { user: AISHA, team_members: [] } }, "GET /qa/questions": { body: catalogue }, ...extra };
}

const events = (id: keyof typeof answers & `PQ-${string}`): SseEvent[] =>
  answerEvents(answers[id].text, answers[id].rest as SseEvent[]);

/** Answers each question from its recorded stream; PQ-02 and PQ-03 get a short answer of their own. */
const asking: Routes[string] = ({ body }) => {
  const id = (body as { question_id: string }).question_id;
  const recorded = id in answers ? events(id as "PQ-01") : answerEvents(`Answer to ${id}.`, [["citations", { outcome: "answered", citations: [] }], ["followups", { questions: [] }], ["trace", { trace_id: `t-${id}` }]]);
  return { stream: sse(recorded) };
};

const question = (id: string) => catalogue.topics.flatMap((t) => t.questions).find((q) => q.id === id)!.question;

const conversation = () => screen.getByRole("log", { name: "Conversation" });
/** The conversation's messages, not the lists inside them (such as an answer's Sources). */
const messages = () => [...conversation().querySelectorAll<HTMLElement>(":scope > ol > li")];
const replies = () => screen.getByRole("group", { name: "Suggested replies" });

/** Asks a question the chat's way: its topic first, then the question. */
async function ask(text: string) {
  const topic = catalogue.topics.find((t) => t.questions.some((q) => q.question === text))!;
  await userEvent.click(await screen.findByRole("button", { name: topic.topic }));
  await userEvent.click(within(replies()).getByRole("button", { name: text }));
}

/** The latest answer in the conversation. */
const answer = () => screen.getAllByRole("region", { name: "Answer" }).at(-1)!;

describe("Q&A page", () => {
  it("AS-3.1: the chat opens by offering the topics, and each topic offers its questions, with no free-text input (FR-020, FR-021)", async () => {
    mockApi(asAisha());
    renderApp("/qa");

    expect(await screen.findByRole("log", { name: "Conversation" })).toHaveTextContent("Which topic would you like to ask about?");
    expect(within(replies()).getAllByRole("button").map((b) => b.textContent)).toEqual(catalogue.topics.map((t) => t.topic));

    let offered = 0;
    for (const topic of catalogue.topics) {
      await userEvent.click(within(replies()).getByRole("button", { name: topic.topic }));
      expect(messages().at(-2)).toHaveTextContent(`You: ${topic.topic}`);
      expect(messages().at(-1)).toHaveTextContent(`Assistant: Here are the questions about ${topic.topic}.`);
      const list = within(replies()).getByRole("list", { name: topic.topic });
      expect(within(list).getAllByRole("button").map((b) => b.textContent)).toEqual(topic.questions.map((q) => q.question));
      offered += topic.questions.length;

      await userEvent.click(within(replies()).getByRole("button", { name: "Change topic" }));
      expect(messages().at(-1)).toHaveTextContent("Which topic would you like to ask about?");
    }
    expect(offered).toBe(14);
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });

  it("AS-3.2: the answer streams in, and each citation marker opens its passage with document, section, version and date (FR-027)", async () => {
    const live = manualSse();
    const calls = mockApi(asAisha({ "POST /qa/ask": { stream: live.stream }, [`GET /qa/passages/${answers.passage.passage_id}`]: { body: answers.passage } }));
    renderApp("/qa");

    await ask("What is the maximum unsecured overdraft limit for an SME Customer?");
    live.send(["token", { text: "The " }], ["token", { text: "maximum " }]);
    await waitFor(() => expect(answer()).toHaveTextContent("The maximum"));
    expect(answer()).toHaveAttribute("aria-busy", "true");
    expect(answer()).not.toHaveTextContent("AED 750,000");

    live.send(...events("PQ-01").slice(2));
    live.end();
    await waitFor(() => expect(answer()).toHaveAttribute("aria-busy", "false"));
    expect(answer()).toHaveTextContent("The maximum unsecured overdraft limit for an SME Customer is AED 750,000");
    expect(calls).toContainEqual({ method: "POST", path: "/qa/ask", body: { question_id: "PQ-01" } });

    const markers = within(answer()).getAllByRole("button", { name: /^Citation \d/ });
    expect(markers.map((m) => m.textContent)).toEqual(["[1]", "[2]", "[3]"]);
    await userEvent.click(markers[0]);
    const popover = await screen.findByRole("dialog", { name: "Cited passage" });
    expect(popover).toHaveTextContent("SME Overdraft Policy");
    expect(popover).toHaveTextContent("RD-02 · 3. Overdraft limits");
    expect(popover).toHaveTextContent("Version 2.0 · effective 1 June 2026");
    await waitFor(() => expect(within(popover).getByText("The maximum unsecured overdraft limit for an SME Customer is AED 750,000.", { selector: "mark" })).toBeInTheDocument());
  });

  it("AS-3.3: a finished answer offers its follow-up questions, and choosing one asks it in the same conversation (FR-026)", async () => {
    const calls = mockApi(asAisha({ "POST /qa/ask": asking }));
    renderApp("/qa");

    await ask("What is the maximum unsecured overdraft limit for an SME Customer?");
    expect(messages().at(-2)).toHaveTextContent("You: What is the maximum unsecured overdraft limit for an SME Customer?");
    const followups = await within(replies()).findByRole("list", { name: "Follow-up questions" });
    expect(within(followups).getAllByRole("button").map((b) => b.textContent)).toEqual([
      "What documents are needed to renew an overdraft Facility?",
      "How must utilisation above the overdraft limit be handled?",
    ]);
    expect(within(replies()).queryByRole("list", { name: "More about Overdrafts" })).not.toBeInTheDocument();

    await userEvent.click(within(followups).getAllByRole("button")[0]);
    await waitFor(() => expect(answer()).toHaveTextContent("Answer to PQ-02."));
    expect(messages().at(-2)).toHaveTextContent("You: What documents are needed to renew an overdraft Facility?");
    const answers = screen.getAllByRole("region", { name: "Answer" });
    expect(answers).toHaveLength(2);
    expect(answers[0]).toHaveTextContent("The maximum unsecured overdraft limit for an SME Customer is AED 750,000");
    expect(calls.filter((c) => c.path === "/qa/ask").map((c) => c.body)).toEqual([{ question_id: "PQ-01" }, { question_id: "PQ-02" }]);

    const more = await within(replies()).findByRole("list", { name: "More about Overdrafts" });
    expect(within(more).getAllByRole("button").map((b) => b.textContent)).toEqual([question("PQ-01"), question("PQ-03")]);
    await userEvent.click(within(replies()).getByRole("button", { name: "Change topic" }));
    expect(within(replies()).getAllByRole("button").map((b) => b.textContent)).toEqual(catalogue.topics.map((t) => t.topic));
    expect(screen.getAllByRole("region", { name: "Answer" })).toHaveLength(2);
  });

  it("AS-3.4: a question no document covers gets the not-found answer, with no citations", async () => {
    mockApi(asAisha({ "POST /qa/ask": asking }));
    renderApp("/qa");

    await ask(question("PQ-12"));
    await waitFor(() => expect(within(answer()).getByRole("status")).toHaveTextContent("No Reference Document covers this question"));
    expect(answer().textContent!.match(/Not found in CBD policy/g), "said once (ticket 45)").toHaveLength(1);
    expect(answer()).toHaveTextContent("Please contact the policy owner, SME Credit Risk.");
    expect(within(answer()).queryAllByRole("button")).toHaveLength(0);
    expect(screen.queryByRole("list", { name: "Sources" })).not.toBeInTheDocument();
  });

  it("AS-3.5: a blocked question shows a polite refusal naming the guardrail, and no answer", async () => {
    mockApi(asAisha({ "POST /qa/ask": asking }));
    renderApp("/qa");

    await ask(question("PQ-13"));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("This question was blocked by a guardrail.");
    expect(alert).toHaveTextContent("Guardrail: injection_screen");
    expect(screen.queryByRole("region", { name: "Answer" })).not.toBeInTheDocument();
  });

  it("AS-3.8: an answer that fails the citation check isn't shown; the guardrail failure is", async () => {
    mockApi(asAisha({
      "POST /qa/ask": { stream: sse([["error", { code: "guardrail_blocked", guardrail: "citation_verifier", message: "x" }], ["trace", { trace_id: "t-9" }]]) },
    }));
    renderApp("/qa");

    await ask("What is the maximum unsecured overdraft limit for an SME Customer?");
    expect(await screen.findByRole("alert")).toHaveTextContent("The answer couldn't be checked against its sources, so it isn't shown.");
    expect(screen.queryByText(/AED 750,000/)).not.toBeInTheDocument();
  });

  it("AS-5.1: the reasoning trace opens from an answer", async () => {
    const traceId = answers["PQ-01"].rest.find(([e]) => e === "trace")![1] as { trace_id: string };
    mockApi(asAisha({
      "POST /qa/ask": asking,
      [`GET /traces/${traceId.trace_id}`]: { body: { trace_id: traceId.trace_id, kind: "qa", started_at: "2026-12-09T10:00:00Z", duration_ms: 5, steps: [] } },
    }));
    renderApp("/qa");

    await ask("What is the maximum unsecured overdraft limit for an SME Customer?");
    await userEvent.click(await screen.findByRole("button", { name: "Show reasoning trace" }));
    expect(await screen.findByRole("dialog", { name: "Reasoning trace" })).toHaveTextContent(traceId.trace_id);
  });
});
