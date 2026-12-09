import { useTranslation } from "react-i18next";

import { CitationPopover } from "@/components/qa/CitationPopover";
import type { Answer } from "@/lib/qa";

/** The answer as it arrives (FR-027), its `[n]` markers turned into citations once they are known. */
export function AnswerStream({ answer }: { answer: Answer }) {
  const { t } = useTranslation();

  if (answer.error) {
    const guardrail = answer.error.guardrail;
    const message =
      answer.error.code === "guardrail_blocked"
        ? t([`qa.blocked.${guardrail}`, "qa.blocked.default"])
        : t("qa.failed");
    return (
      <div role="alert" className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-900">
        <p>{message}</p>
        {guardrail && (
          <p className="mt-1 text-xs">
            {t("qa.guardrail")} <span dir="ltr" className="font-mono">{guardrail}</span>
          </p>
        )}
      </div>
    );
  }

  const byMarker = new Map(answer.citations.map((c) => [c.marker, c]));
  const parts = (answer.outcome === "not_found" ? withoutNotFoundPrefix(answer.text) : answer.text).split(/(\[\d+\])/);
  const body = (
    <p dir="ltr" lang="en" className="leading-relaxed">
      {parts.map((part, i) => {
        const marker = /^\[(\d+)\]$/.exec(part);
        const citation = marker ? byMarker.get(Number(marker[1])) : undefined;
        return citation ? <CitationPopover key={i} citation={citation} /> : <span key={i}>{part}</span>;
      })}
    </p>
  );

  return (
    <div aria-live="polite" aria-busy={answer.status === "streaming"} aria-label={t("qa.answer")} role="region">
      {answer.outcome === "not_found" ? (
        <div role="status" className="rounded-md border border-amber-200 bg-amber-50 p-3 text-sm">
          <p className="mb-1 font-semibold">{t("qa.notFound")}</p>
          {body}
        </div>
      ) : (
        body
      )}
      {answer.status === "streaming" && <span className="text-sm text-muted-foreground">{t("qa.answering")}</span>}
    </div>
  );
}

/** The not-found answer starts with the phrase its (translated) title already shows (FR-024):
 *  say it once (ticket 45). The backend's text stays as it is, for the eval and the trace. */
function withoutNotFoundPrefix(text: string): string {
  const rest = text.replace(/^Not found in CBD policy:\s*/, "");
  return rest === text ? text : rest.charAt(0).toUpperCase() + rest.slice(1);
}
