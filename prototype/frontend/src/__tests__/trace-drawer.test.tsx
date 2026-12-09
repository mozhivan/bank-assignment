import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { mockApi } from "@/test/api";
import digest from "@/test/fixtures/digest-aisha.json";
import trace from "@/test/fixtures/trace-qa.json";
import { renderApp, renderWithQueries } from "@/test/render";

const steps = () => within(screen.getByRole("list", { name: "Steps" })).getAllByRole("listitem", { name: /^Step / });

describe("trace drawer", () => {
  it("AS-5.1: lists every step in order with its kind and duration, the model calls marked MOCK", async () => {
    mockApi({ [`GET /traces/${trace.trace_id}`]: { body: trace } });
    renderWithQueries(<TraceDrawer traceId={trace.trace_id} onClose={() => {}} />);

    const dialog = await screen.findByRole("dialog", { name: "Reasoning trace" });
    await within(dialog).findByRole("list", { name: "Steps" });
    expect(steps()).toHaveLength(trace.steps.length);
    expect(steps().map((s) => s.getAttribute("data-kind"))).toEqual(trace.steps.map((s) => s.kind));
    const model = steps().find((s) => s.getAttribute("data-kind") === "model")!;
    expect(within(model).getByText("MOCK")).toBeInTheDocument();
    expect(model).toHaveTextContent(`${trace.steps.find((s) => s.kind === "model")!.duration_ms} ms`);
  });

  it("AS-5.1: shows guardrails passing or failing, and the passages retrieved with their scores and exclusions", async () => {
    const failing = { ...trace, steps: trace.steps.map((s) => (s.name === "relevance_threshold" ? { ...s, passed: false } : s)) };
    mockApi({ [`GET /traces/${trace.trace_id}`]: { body: failing } });
    renderWithQueries(<TraceDrawer traceId={trace.trace_id} onClose={() => {}} />);

    await screen.findByRole("list", { name: "Steps" });
    const relevance = steps().find((s) => s.textContent?.includes("relevance_threshold"))!;
    expect(within(relevance).getByText("Failed")).toBeInTheDocument();
    expect(within(steps().find((s) => s.textContent?.includes("injection_screen"))!).getByText("Passed")).toBeInTheDocument();

    const retrieval = steps().find((s) => s.getAttribute("data-kind") === "retrieval")!;
    expect(retrieval).toHaveTextContent("Excluded before ranking: 2 restricted, 5 superseded, 0 quarantined.");
    const rows = within(within(retrieval).getByRole("table")).getAllByRole("row").slice(1);
    expect(rows[0]).toHaveTextContent("RD-02 v2.0");
    expect(rows[0]).toHaveTextContent("3. Overdraft limits");
    expect(rows[0]).toHaveTextContent("0.0328");
    expect(rows[0]).toHaveTextContent("0.906");

    const tool = steps().find((s) => s.getAttribute("data-kind") === "tool")!;
    await userEvent.click(within(tool).getByText("Input, output and detail"));
    expect(within(tool).getByText("Arguments")).toBeInTheDocument();
    expect(within(tool).getByText("Result")).toBeInTheDocument();
  });

  it("AS-5.2: links to the same trace in the telemetry dashboard", async () => {
    mockApi({ [`GET /traces/${trace.trace_id}`]: { body: trace } });
    renderWithQueries(<TraceDrawer traceId={trace.trace_id} onClose={() => {}} />);

    const link = await screen.findByRole("link", { name: "Open in the telemetry dashboard" });
    expect(link).toHaveAttribute("href", `http://localhost:18888/traces/detail/${trace.trace_id}`);
  });

  it("AS-2.6: Show reasoning trace on a Digest entry opens that Customer's rule results, score and model call", async () => {
    const first = digest.entries[0];
    const other = digest.entries[1];
    const step = (seq: number, kind: string, name: string, customer?: string, output = "") => ({
      seq, kind, name, passed: kind === "guardrail" ? true : null, duration_ms: seq, input_summary: null, output_summary: output,
      detail: customer ? { customer_id: customer, provider: kind === "model" ? "mock" : undefined } : {},
    });
    const digestTrace = {
      trace_id: digest.trace_id, kind: "digest", started_at: digest.built_at, duration_ms: 900,
      steps: [
        step(1, "guardrail", "access_guard"),
        step(2, "rule", "overdraft_limit_breach", first.customer.id, "Overdraft Limit Breach (High): utilisation > 100% of limit"),
        step(3, "rule", "priority_score", first.customer.id, "3 × 1.5 × 1.574 + 2 × 1.0 × 1.574 = 10.231"),
        step(4, "rule", "customer_news", other.customer.id, "Customer News (High)"),
        step(5, "model", "MODEL (MOCK)", first.customer.id, first.reason ?? ""),
        step(6, "model", "MODEL (MOCK)", other.customer.id),
      ],
    };
    mockApi({
      "GET /me": { body: { user: { id: digest.rm.id, username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" }, team_members: [] } },
      "GET /digest": { body: digest },
      [`GET /traces/${digest.trace_id}`]: { body: digestTrace },
    });
    renderApp("/digest");

    const card = (await screen.findAllByRole("article"))[0];
    await userEvent.click(within(card).getByRole("button", { name: "Show reasoning trace" }));

    await screen.findByRole("list", { name: "Steps" });
    expect(steps().map((s) => s.textContent)).toEqual([
      expect.stringContaining("access_guard"),
      expect.stringContaining("Overdraft Limit Breach (High)"),
      expect.stringContaining("= 10.231"),
      expect.stringContaining("MOCK"),
    ]);
    expect(screen.getByText(/2 steps for other Customers are hidden/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Show the whole trace" }));
    expect(steps()).toHaveLength(6);
  });
});
