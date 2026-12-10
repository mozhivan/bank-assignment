import { MessageCircle, X } from "lucide-react";
import { useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { useLocation } from "react-router";

import { QaChatPanel } from "@/components/qa/QaChatPanel";
import { Button } from "@/components/ui/button";

/** The Q&A chat on every page but the Q&A page itself (FR-020): a round button in the bottom
 *  corner on the reading-end side opens a compact panel above it. Logical `end-*` utilities put
 *  it bottom-right in English and bottom-left in Arabic (FR-110). */
export function QaWidget() {
  const { pathname } = useLocation();
  if (pathname === "/qa" || pathname.startsWith("/qa/")) return null;
  return <Widget />;
}

function Widget() {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const launcher = useRef<HTMLButtonElement>(null);
  const panelId = useId();
  const titleId = useId();

  const close = () => {
    setOpen(false);
    launcher.current?.focus();
  };

  return (
    <>
      {open && (
        <section
          id={panelId}
          role="dialog"
          aria-labelledby={titleId}
          className="fixed end-4 bottom-24 z-40 flex w-[min(26rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-xl border bg-background shadow-2xl max-sm:inset-0 max-sm:z-50 max-sm:w-full max-sm:rounded-none max-sm:border-0 sm:end-6"
        >
          <header className="flex items-center gap-2 border-b bg-brand-dark px-4 py-2.5 text-white">
            <MessageCircle className="size-4" aria-hidden="true" />
            <h2 id={titleId} className="flex-1 text-sm font-semibold">
              {t("nav.qa")}
            </h2>
            <Button
              variant="ghost"
              size="icon"
              className="size-7 text-white hover:bg-white/15 hover:text-white"
              aria-label={t("qa.widget.close")}
              onClick={close}
            >
              <X aria-hidden="true" />
            </Button>
          </header>
          {/* Mounted on opening, so the catalogue is fetched only once the widget is first opened. */}
          <QaChatPanel variant="widget" autoFocus />
        </section>
      )}
      <button
        ref={launcher}
        type="button"
        aria-label={t("qa.widget.open")}
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => (open ? close() : setOpen(true))}
        className="fixed end-4 bottom-6 z-40 grid size-14 place-items-center rounded-full bg-primary text-primary-foreground shadow-lg transition hover:bg-primary/90 focus-visible:ring-4 focus-visible:ring-ring/50 focus-visible:outline-none sm:end-6"
      >
        {open ? <X className="size-6" aria-hidden="true" /> : <MessageCircle className="size-6" aria-hidden="true" />}
      </button>
    </>
  );
}
