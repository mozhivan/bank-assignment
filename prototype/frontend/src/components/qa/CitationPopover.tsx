import { Popover } from "radix-ui";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { formatDate } from "@/lib/format";
import { usePassage, type Citation } from "@/lib/qa";

/** The passage text with the cited quote marked, when the quote is found in it. */
function Marked({ text, quote }: { text: string; quote: string }) {
  const at = text.indexOf(quote);
  if (at < 0) return <>{text}</>;
  return (
    <>
      {text.slice(0, at)}
      <mark className="bg-brand-lime/40">{quote}</mark>
      {text.slice(at + quote.length)}
    </>
  );
}

/** A citation marker that opens the cited passage with its document, section, version and
 *  effective date (AS-3.2). The passage is fetched, access-checked, when it is opened. */
export function CitationPopover({ citation }: { citation: Citation }) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const passage = usePassage(citation.passage_id, open);

  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger asChild>
        <button
          type="button"
          className="mx-0.5 rounded bg-primary/10 px-1 align-super text-xs font-semibold text-primary hover:bg-primary/20"
          aria-label={t("qa.citation", { n: citation.marker, title: citation.title, section: citation.section })}
        >
          [{citation.marker}]
        </button>
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content
          side="bottom"
          align="start"
          className="z-50 w-96 max-w-[90vw] space-y-2 rounded-md border bg-background p-3 text-sm shadow-md"
          aria-label={t("qa.citedPassage")}
        >
          <div dir="ltr" lang="en">
            <div className="font-semibold">{citation.title}</div>
            <div className="text-muted-foreground">
              {citation.doc_id} · {citation.section}
            </div>
          </div>
          <div className="text-xs text-muted-foreground">
            {t("qa.version", { version: citation.version })} · {t("qa.effective", { date: formatDate(citation.effective_date) })}
          </div>
          <blockquote className="border-s-2 border-primary ps-2" dir="ltr" lang="en">
            {passage.data ? <Marked text={passage.data.text} quote={citation.quote} /> : citation.quote}
          </blockquote>
          <Popover.Arrow className="fill-background" />
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
