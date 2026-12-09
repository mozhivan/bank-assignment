// Placeholder: proves the Vitest + Testing Library + i18n harness works (T-007).
// Named without spec IDs, so it covers nothing in the coverage matrix.
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SyntheticBadge } from "@/components/SyntheticBadge";
import i18n from "@/i18n";

describe("test harness", () => {
  it("renders a component with its English label", () => {
    render(<SyntheticBadge />);
    expect(screen.getByRole("status")).toHaveTextContent("Prototype: synthetic data");
  });

  it("renders the Arabic label after a language change", async () => {
    await i18n.changeLanguage("ar");
    render(<SyntheticBadge />);
    expect(screen.getByRole("status")).toHaveTextContent("نموذج أولي: بيانات تجريبية");
  });
});
