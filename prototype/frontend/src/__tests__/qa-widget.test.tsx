import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { answerEvents, mockApi, sse, type Routes, type SseEvent } from "@/test/api";
import answers from "@/test/fixtures/qa-answers.json";
import catalogue from "@/test/fixtures/qa-catalogue.json";
import { renderApp } from "@/test/render";

const AISHA = { id: "u-1", username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };

const routes: Routes = {
  "GET /me": { body: { user: AISHA, team_members: [] } },
  "GET /outbox": { body: { emails: [] } },
  "GET /qa/questions": { body: catalogue },
  "POST /qa/ask": { stream: sse(answerEvents(answers["PQ-01"].text, answers["PQ-01"].rest as SseEvent[])) },
};

const overdrafts = catalogue.topics.find((t) => t.questions.some((q) => q.id === "PQ-01"))!;
const pq01 = overdrafts.questions.find((q) => q.id === "PQ-01")!.question;

const launcher = () => screen.getByRole("button", { name: "Ask the assistant" });
const widget = () => screen.getByRole("dialog", { name: "Policy & Product Q&A" });

describe("Chat widget", () => {
  it("AS-3.1: on another page, the corner button opens the chat, which offers the topics and answers with citations and a trace (FR-020)", async () => {
    mockApi(routes);
    renderApp("/outbox");

    expect(await screen.findByRole("button", { name: "Ask the assistant" })).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByRole("dialog", { name: "Policy & Product Q&A" })).not.toBeInTheDocument();

    await userEvent.click(launcher());
    expect(launcher()).toHaveAttribute("aria-expanded", "true");
    const chat = within(widget());
    expect(await chat.findByRole("log", { name: "Conversation" })).toHaveTextContent("Which topic would you like to ask about?");

    await userEvent.click(chat.getByRole("button", { name: overdrafts.topic }));
    await userEvent.click(chat.getByRole("button", { name: pq01 }));
    const answer = await chat.findByRole("region", { name: "Answer" });
    expect(await within(answer).findByRole("button", { name: /^Citation 1/ })).toBeInTheDocument();
    expect(await chat.findByRole("button", { name: "Show reasoning trace" })).toBeInTheDocument();
  });

  it("FR-020: the Q&A page shows the chat without the button, and carries on the widget's conversation", async () => {
    mockApi(routes);
    renderApp("/outbox");

    await userEvent.click(await screen.findByRole("button", { name: "Ask the assistant" }));
    await userEvent.click(await within(widget()).findByRole("button", { name: overdrafts.topic }));

    await userEvent.click(screen.getByRole("link", { name: "Policy & Product Q&A" }));
    const log = await screen.findByRole("log", { name: "Conversation" });
    expect(log).toHaveTextContent(`You: ${overdrafts.topic}`);
    expect(screen.queryByRole("button", { name: "Ask the assistant" })).not.toBeInTheDocument();
    expect(screen.queryByRole("dialog", { name: "Policy & Product Q&A" })).not.toBeInTheDocument();
  });

  it("FR-020: opening the widget moves focus into it, and closing it returns focus to the button", async () => {
    mockApi(routes);
    renderApp("/outbox");

    await userEvent.click(await screen.findByRole("button", { name: "Ask the assistant" }));
    const first = await within(widget()).findByRole("button", { name: catalogue.topics[0].topic });
    expect(document.activeElement).toBe(first);

    await userEvent.click(within(widget()).getByRole("button", { name: "Close the chat" }));
    expect(screen.queryByRole("dialog", { name: "Policy & Product Q&A" })).not.toBeInTheDocument();
    expect(document.activeElement).toBe(launcher());
  });
});
