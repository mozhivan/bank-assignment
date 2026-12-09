import { screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { mockApi } from "@/test/api";
import kb from "@/test/fixtures/kb.json";
import { renderApp } from "@/test/render";

const RM = { id: "u-1", username: "rm.aisha", display_name: "Aisha Al Mansoori", role: "rm", team_id: "t-1" };
const LEAD = { id: "u-3", username: "tl.layla", display_name: "Layla Nasser", role: "team_lead", team_id: "t-1" };

function open(user: typeof RM, documents: unknown) {
  mockApi({ "GET /me": { body: { user, team_members: [] } }, "GET /kb/documents": { body: documents }, "GET /kb/ingestion-runs": { body: kb.runs } });
  renderApp("/knowledge");
}

const row = (docId: string, version?: string) =>
  within(screen.getByRole("table", { name: "Reference Documents" }))
    .getAllByRole("row")
    .find((r) => r.textContent?.includes(docId) && (!version || r.textContent.includes(`v${version}`)))!;
const passages = (docId: string) => String(kb.rm.documents.find((d) => d.doc_id === docId)!.passage_count);
const cells = (r: HTMLElement) => within(r).getAllByRole("cell").map((c) => c.textContent);

describe("Knowledge Base page", () => {
  it("AS-6.1: each Reference Document that is not Restricted shows title, type, format, version, effective date, status, access level and passage count", async () => {
    open(RM, kb.rm);

    await screen.findByRole("table", { name: "Reference Documents" });
    expect(within(screen.getByRole("table", { name: "Reference Documents" })).getAllByRole("row")).toHaveLength(kb.rm.documents.length);
    expect(cells(row("RD-02"))).toEqual(["RD-02", "SME Overdraft Policy", "Policy", "PDF", "v2.0", "1 June 2026", "Effective", "Standard", passages("RD-02")]);
    expect(cells(row("RD-01"))).toEqual(["RD-01", "SME Overdraft Policy", "Policy", "PDF", "v1.0", "1 March 2024", "Superseded", "Standard", passages("RD-01")]);
  });

  it.each([
    ["an RM", RM, kb.rm],
    ["the Team Lead", LEAD, kb.lead],
  ])("AS-6.2: %s sees no Restricted Document in the Knowledge Base", async (_, user, documents) => {
    open(user, documents);

    const table = await screen.findByRole("table", { name: "Reference Documents" });
    expect(documents.documents.some((d) => d.doc_id === "RD-10")).toBe(true);
    expect(table).not.toHaveTextContent("RD-10");
    expect(screen.queryByText("SME Pricing Exceptions Guideline")).not.toBeInTheDocument();
    expect(screen.queryByText("Restricted")).not.toBeInTheDocument();
    expect(screen.queryByText("Not viewable for your role")).not.toBeInTheDocument();
    for (const d of documents.documents.filter((d) => d.access_level !== "restricted")) {
      expect(table).toHaveTextContent(d.doc_id);
    }
  });

  it("AS-6.3: the latest ingestion runs show start, duration, counts, quarantined passages and failures", async () => {
    open(RM, kb.rm);

    const runs = await screen.findByRole("table", { name: "Ingestion runs" });
    const rows = within(runs).getAllByRole("row").slice(1);
    expect(rows).toHaveLength(kb.runs.runs.length);
    expect(within(rows[0]).getAllByRole("cell").map((c) => c.textContent)).toEqual([
      expect.stringMatching(/^9 December 2026/), "2.5 s", "0", "2", "10", "0", "0",
    ]);
    expect(screen.getByText("RD-13_broken.pdf: could not parse PDF")).toBeInTheDocument();
  });
});
