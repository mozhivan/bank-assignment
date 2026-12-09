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
  it("AS-6.1: each Reference Document shows title, type, format, version, effective date, status, access level and passage count", async () => {
    open(RM, kb.rm);

    await screen.findByRole("table", { name: "Reference Documents" });
    expect(within(screen.getByRole("table", { name: "Reference Documents" })).getAllByRole("row")).toHaveLength(kb.rm.documents.length + 1);
    expect(cells(row("RD-02"))).toEqual(["RD-02", "SME Overdraft Policy", "Policy", "PDF", "v2.0", "1 June 2026", "Effective", "Standard", passages("RD-02")]);
    expect(cells(row("RD-01"))).toEqual(["RD-01", "SME Overdraft Policy", "Policy", "PDF", "v1.0", "1 March 2024", "Superseded", "Standard", passages("RD-01")]);
  });

  it("AS-6.2: an RM sees a Restricted Document by title only, marked Restricted", async () => {
    open(RM, kb.rm);

    await screen.findByRole("table", { name: "Reference Documents" });
    expect(cells(row("RD-10"))).toEqual(["RD-10", "SME Pricing Exceptions Guideline", "Not viewable for your role", "Restricted", ""]);
  });

  it("AS-6.2: the Team Lead sees the Restricted Document's details", async () => {
    open(LEAD, kb.lead);

    await screen.findByRole("table", { name: "Reference Documents" });
    const rd10 = kb.lead.documents.find((d) => d.doc_id === "RD-10")!;
    expect(cells(row("RD-10"))).toEqual(["RD-10", rd10.title, rd10.type, "MD", `v${rd10.version}`, "1 April 2026", "Effective", "Restricted", String(rd10.passage_count)]);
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
