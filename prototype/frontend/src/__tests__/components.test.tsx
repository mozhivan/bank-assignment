// FR-131: component tests for the Digest entry, the citation popover, the Draft editor and the
// language switch, each rendered on its own rather than through its page.
import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { DigestEntryCard } from "@/components/digest/DigestEntryCard";
import { DraftEditor, editsFrom } from "@/components/followup/DraftEditor";
import { LanguageSwitch } from "@/components/LanguageSwitch";
import { CitationPopover } from "@/components/qa/CitationPopover";
import { SyntheticBadge } from "@/components/SyntheticBadge";
import i18n, { STORAGE_KEY } from "@/i18n";
import type { DigestEntry } from "@/lib/digest";
import type { Batch } from "@/lib/followup";
import type { Citation } from "@/lib/qa";
import { mockApi } from "@/test/api";
import digest from "@/test/fixtures/digest-aisha.json";
import fx from "@/test/fixtures/followup.json";
import answers from "@/test/fixtures/qa-answers.json";
import { renderWithQueries } from "@/test/render";

const entry = digest.entries[0] as DigestEntry;
const batch = fx.batch as Batch;
const citation = (answers["PQ-01"].rest[0][1] as { citations: Citation[] }).citations[0];

describe("DigestEntryCard", () => {
  it("FR-131: colours each Alert chip by severity and shows its figures", () => {
    renderWithQueries(<DigestEntryCard entry={entry} rank={1} />);

    const [overdraft, kyc] = within(screen.getByRole("list", { name: "Alerts" })).getAllByRole("listitem");
    expect(within(overdraft).getByText(/Overdraft Limit Breach/)).toHaveClass("bg-red-50");
    expect(within(kyc).getByText(/KYC Review Due/)).toHaveClass("bg-amber-50");
    expect(overdraft).toHaveTextContent("Utilisation 104%");
    expect(screen.getByLabelText("Rank 1")).toHaveTextContent("1");
    expect(screen.getByText("Exposure AED 2,750,000")).toBeInTheDocument();
  });

  it("ticket 50: shows the rank as a badge and marks the card with its highest Alert severity", () => {
    renderWithQueries(<DigestEntryCard entry={entry} rank={1} />);
    const card = screen.getByRole("article");
    expect(screen.getByLabelText("Rank 1")).toHaveClass("rounded-full");
    expect(card).toHaveAttribute("data-severity", "High");
    expect(card).toHaveClass("border-s-4", "border-s-red-500");
  });

  it("ticket 50: a card whose highest Alert is Medium gets the Medium accent", () => {
    const medium = digest.entries.find((e) => e.alerts.every((a) => a.severity !== "High") && e.alerts.some((a) => a.severity === "Medium")) as DigestEntry;
    renderWithQueries(<DigestEntryCard entry={medium} rank={3} />);
    expect(screen.getByRole("article")).toHaveAttribute("data-severity", "Medium");
    expect(screen.getByRole("article")).toHaveClass("border-s-amber-500");
  });

  it("FR-131: keeps the generated reason and talking points English, left to right", () => {
    renderWithQueries(<DigestEntryCard entry={entry} rank={1} />);

    const reason = screen.getByText(entry.reason!);
    expect(reason.closest("[dir]")).toHaveAttribute("dir", "ltr");
    expect(reason.closest("[lang]")).toHaveAttribute("lang", "en");
    expect(within(screen.getByRole("list", { name: "Talking points" })).getAllByRole("listitem")).toHaveLength(entry.talking_points.length);
  });

  it("FR-131: offers the reasoning trace only when the page can open it, with the entry's trace ID", async () => {
    const { unmount } = renderWithQueries(<DigestEntryCard entry={entry} rank={1} />);
    expect(screen.queryByRole("button", { name: "Show reasoning trace" })).not.toBeInTheDocument();
    unmount();

    const onShowTrace = vi.fn();
    renderWithQueries(<DigestEntryCard entry={entry} rank={1} onShowTrace={onShowTrace} />);
    await userEvent.click(screen.getByRole("button", { name: "Show reasoning trace" }));
    expect(onShowTrace).toHaveBeenCalledWith(entry.trace_id);
  });
});

describe("CitationPopover", () => {
  it("FR-131: shows the quote at once, then the whole passage with the quote marked", async () => {
    let release!: () => void;
    const loaded = new Promise<void>((r) => (release = r));
    mockApi({ [`GET /qa/passages/${citation.passage_id}`]: async () => (await loaded, { body: answers.passage }) });
    renderWithQueries(<CitationPopover citation={citation} />);

    await userEvent.click(screen.getByRole("button", { name: `Citation 1: ${citation.title}, ${citation.section}` }));
    const popover = await screen.findByRole("dialog", { name: "Cited passage" });
    expect(popover).toHaveTextContent(citation.quote);
    expect(popover.querySelector("mark")).toBeNull();

    release();
    await waitFor(() => expect(popover.querySelector("mark")).toHaveTextContent(citation.quote));
    expect(popover).toHaveTextContent("Limits above AED 750,000 must be secured");
    expect(popover).toHaveTextContent(`Version ${citation.version} · effective 1 June 2026`);
  });

  it("FR-131: shows the passage unmarked if it no longer contains the quote", async () => {
    mockApi({ [`GET /qa/passages/${citation.passage_id}`]: { body: { ...answers.passage, text: "Different wording." } } });
    renderWithQueries(<CitationPopover citation={citation} />);

    await userEvent.click(screen.getByRole("button", { name: /^Citation 1/ }));
    const popover = await screen.findByRole("dialog", { name: "Cited passage" });
    await waitFor(() => expect(popover).toHaveTextContent("Different wording."));
    expect(popover.querySelector("mark")).toBeNull();
  });
});

/** The editor as a page holds it: changes kept outside, read back through `editsFrom`. */
function Editor({ readOnly = false, onEdits }: { readOnly?: boolean; onEdits?: (edits: ReturnType<typeof editsFrom>) => void }) {
  const [changes, setChanges] = useState<Record<string, Record<string, unknown>>>({});
  return (
    <>
      <DraftEditor
        batch={batch}
        contacts={fx.customer.contacts}
        readOnly={readOnly}
        changes={changes}
        onChange={(id, field, value) => setChanges((c) => ({ ...c, [id]: { ...c[id], [field]: value } }))}
      />
      <button type="button" onClick={() => onEdits?.(editsFrom(batch, changes))}>
        collect
      </button>
    </>
  );
}

describe("DraftEditor", () => {
  it("FR-131: sends only the fields the RM changed, and a field changed back is not sent", async () => {
    const onEdits = vi.fn();
    renderWithQueries(<Editor onEdits={onEdits} />);
    const task = batch.drafts.find((d) => d.kind === "task")!;

    await userEvent.clear(screen.getByLabelText("Task 1"));
    await userEvent.type(screen.getByLabelText("Task 1"), "Send the LC sheet");
    const subject = screen.getByLabelText("Subject");
    const original = (subject as HTMLInputElement).value;
    await userEvent.type(subject, "!");
    await userEvent.type(subject, "{Backspace}");
    expect(subject).toHaveValue(original);
    await userEvent.click(screen.getByRole("button", { name: "collect" }));

    expect(onEdits).toHaveBeenLastCalledWith([{ draft_id: task.id, changes: { description: "Send the LC sheet" } }]);
  });

  it("FR-131: edits list fields one item per line, dropping blank lines", async () => {
    const onEdits = vi.fn();
    renderWithQueries(<Editor onEdits={onEdits} />);
    const report = batch.drafts.find((d) => d.kind === "call_report")!;

    const risks = screen.getByLabelText("Risks");
    await userEvent.clear(risks);
    await userEvent.type(risks, "Single supplier{Enter}{Enter}FX exposure");
    expect(risks).toHaveValue("Single supplier\n\nFX exposure");
    await userEvent.click(screen.getByRole("button", { name: "collect" }));

    expect(onEdits).toHaveBeenLastCalledWith([{ draft_id: report.id, changes: { risks: ["Single supplier", "FX exposure"] } }]);
  });

  it("FR-131: read-only shows every Draft but lets nothing change", async () => {
    renderWithQueries(<Editor readOnly />);

    for (const label of ["Summary", "Customer needs", "Risks", "Task 1", "Task 1 due date", "Subject", "Body"]) {
      expect(screen.getByLabelText(label)).toHaveAttribute("readonly");
    }
    expect(screen.getByRole("combobox", { name: "To" })).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Subject"), "x");
    expect(screen.getByLabelText("Subject")).not.toHaveValue(expect.stringContaining("x"));
  });
});

describe("LanguageSwitch", () => {
  it("FR-131: is labelled in the language it switches to, and switches the whole page's language and direction", async () => {
    renderWithQueries(<LanguageSwitch />);

    const button = screen.getByRole("button", { name: /العربية/ });
    expect(button).toHaveAttribute("lang", "ar");
    await userEvent.click(button);

    expect(i18n.language).toBe("ar");
    expect(document.documentElement).toHaveAttribute("dir", "rtl");
    expect(document.documentElement).toHaveAttribute("lang", "ar");
    expect(localStorage.getItem(STORAGE_KEY)).toBe("ar");
    const back = screen.getByRole("button", { name: /English/ });
    expect(back).toHaveAttribute("lang", "en");

    await userEvent.click(back);
    expect(document.documentElement).toHaveAttribute("dir", "ltr");
    expect(localStorage.getItem(STORAGE_KEY)).toBe("en");
  });
});

describe("SyntheticBadge", () => {
  it("NFR-007: reads the full \"Prototype: synthetic data\" in both languages, never a short form", async () => {
    renderWithQueries(<SyntheticBadge />);
    expect(screen.getByRole("status")).toHaveTextContent(/^Prototype: synthetic data$/);

    await i18n.changeLanguage("ar");
    try {
      await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent(/^نموذج أولي: بيانات تجريبية$/));
    } finally {
      await i18n.changeLanguage("en");
    }
  });
});
