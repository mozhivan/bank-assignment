import { ListTree } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";

import { AnswerStream } from "@/components/qa/AnswerStream";
import { QuestionPicker, useQuestionLabel } from "@/components/qa/QuestionPicker";
import { TraceDrawer } from "@/components/trace/TraceDrawer";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/format";
import { useAnswer, useCatalogue } from "@/lib/qa";

/** Policy and product Q&A (US-3): pick a question, read the cited answer as it streams. */
export function QaPage() {
  const { t } = useTranslation();
  const catalogue = useCatalogue();
  const { answer, ask } = useAnswer();
  const label = useQuestionLabel();
  const [traceOpen, setTraceOpen] = useState(false);

  const questions = new Map((catalogue.data?.topics ?? []).flatMap((topic) => topic.questions.map((q) => [q.id, q] as const)));
  const asked = answer.questionId ? questions.get(answer.questionId) : undefined;
  const finished = answer.status === "done" || answer.status === "failed";

  return (
    <section className="space-y-4">
      <div>
        <h1 className="text-2xl font-semibold text-brand-dark">{t("nav.qa")}</h1>
        <p className="text-sm text-muted-foreground">{t("qa.intro")}</p>
      </div>
      <div className="grid gap-6 md:grid-cols-[minmax(16rem,22rem)_1fr]">
        <div>
          {catalogue.isPending && <p role="status" className="text-muted-foreground">{t("auth.loading")}</p>}
          {catalogue.isError && <p role="alert" className="text-destructive">{t("error.generic")}</p>}
          {catalogue.data && <QuestionPicker catalogue={catalogue.data} current={answer.questionId} onAsk={ask} />}
        </div>

        <div className="min-w-0 space-y-4">
          {!asked ? (
            <p className="text-muted-foreground">{t("qa.empty")}</p>
          ) : (
            <article className="space-y-4 rounded-lg border bg-background p-4 shadow-xs" aria-labelledby="asked-question">
              <h2 id="asked-question" className="text-lg font-semibold text-brand-dark">
                {label(asked)}
              </h2>
              <AnswerStream answer={answer} />

              {finished && answer.citations.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold">{t("qa.sources")}</h3>
                  <ol className="mt-1 space-y-0.5 text-xs text-muted-foreground" aria-label={t("qa.sources")}>
                    {answer.citations.map((c) => (
                      <li key={c.marker}>
                        [{c.marker}] <span dir="ltr">{c.title}, {c.section}</span> · {t("qa.version", { version: c.version })} ·{" "}
                        {t("qa.effective", { date: formatDate(c.effective_date) })}
                      </li>
                    ))}
                  </ol>
                </div>
              )}

              {finished && answer.followups.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold">{t("qa.followups")}</h3>
                  <ul className="mt-2 flex flex-wrap gap-2" aria-label={t("qa.followups")}>
                    {answer.followups.map((f) => {
                      const q = questions.get(f.id);
                      return (
                        <li key={f.id}>
                          <Button variant="outline" size="sm" className="h-auto py-1 text-start whitespace-normal" onClick={() => ask(f.id)}>
                            {q ? label(q) : f.question}
                          </Button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}

              {finished && answer.traceId && (
                <Button variant="link" size="sm" className="h-auto px-0" onClick={() => setTraceOpen(true)}>
                  <ListTree aria-hidden="true" />
                  {t("trace.show")}
                </Button>
              )}
            </article>
          )}
        </div>
      </div>
      <TraceDrawer traceId={traceOpen ? answer.traceId : null} onClose={() => setTraceOpen(false)} />
    </section>
  );
}
