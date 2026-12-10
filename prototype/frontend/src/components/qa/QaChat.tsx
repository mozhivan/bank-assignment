import { Bot, ListTree } from "lucide-react";
import { Fragment, useEffect, useRef, type ReactNode } from "react";
import { useTranslation } from "react-i18next";

import { AnswerStream } from "@/components/qa/AnswerStream";
import { useQuestionLabel, useTopicName } from "@/components/qa/labels";
import { Button } from "@/components/ui/button";
import { formatDate } from "@/lib/format";
import { useQaConversation, type Step } from "@/components/qa/conversation";
import { type Answer, type Catalogue, type Question } from "@/lib/qa";
import { cn } from "@/lib/utils";

type Props = {
  catalogue: Catalogue;
  onShowTrace: (traceId: string) => void;
  /** `page` on the Q&A page; `widget` in the compact panel the corner button opens on other pages. */
  variant?: "page" | "widget";
  /** Puts focus on the first suggested reply when the chat appears (the widget, as it opens). */
  autoFocus?: boolean;
};

/** Policy and product Q&A as a chat (AS-3.1, FR-020). The assistant offers the topics, then the
 *  chosen topic's questions, then each answer's follow-ups; the RM replies only by choosing one,
 *  so there is no free-text input (FR-021). Earlier messages stay in the conversation, which the
 *  page and the widget share (`QaConversationProvider`). */
export function QaChat({ catalogue, onShowTrace, variant = "page", autoFocus = false }: Props) {
  const { t } = useTranslation();
  const label = useQuestionLabel();
  const topicName = useTopicName();
  const { steps, setSteps, answer, ask } = useQaConversation();
  const log = useRef<HTMLDivElement>(null);
  const repliesRef = useRef<HTMLDivElement>(null);
  const keepFocus = useRef(false);

  const byId = new Map(catalogue.topics.flatMap((topic) => topic.questions.map((q) => [q.id, { question: q, topic }] as const)));
  const last = steps.at(-1);
  const finished = answer.status === "done" || answer.status === "failed";

  /** Adds the RM's choice; the answer shown so far is kept as it is. */
  const choose = (step: Step) => {
    keepFocus.current = true;
    setSteps((all) => [...all.map((s) => (s.kind === "question" && s.answer === null ? { ...s, answer } : s)), step]);
  };
  const askQuestion = (id: string) => {
    const found = byId.get(id);
    if (!found) return;
    choose({ kind: "question", ...found, answer: null });
    ask(id);
  };

  useEffect(() => {
    if (log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [steps.length, answer.text, answer.status]);

  useEffect(() => {
    if (autoFocus) repliesRef.current?.querySelector("button")?.focus();
  }, [autoFocus]);

  // The button just chosen has gone: move focus to the new replies, unless the RM went elsewhere meanwhile.
  useEffect(() => {
    const first = repliesRef.current?.querySelector("button");
    const focusLost = document.activeElement === document.body || repliesRef.current?.contains(document.activeElement);
    if (keepFocus.current && first && focusLost) {
      first.focus();
      keepFocus.current = false;
    }
  });

  const changeTopic = (
    <Button variant="ghost" size="sm" onClick={() => choose({ kind: "menu" })}>
      {t("qa.chat.changeTopic")}
    </Button>
  );
  const questionList = (name: string, questions: Question[]) =>
    questions.length > 0 && (
      <div className="space-y-1.5">
        <p className="text-xs font-medium text-muted-foreground">{name}</p>
        <ul aria-label={name} className="flex flex-wrap gap-2">
          {questions.map((q) => (
            <li key={q.id}>
              <QuickReply onClick={() => askQuestion(q.id)}>{label(q)}</QuickReply>
            </li>
          ))}
        </ul>
      </div>
    );

  let replies: ReactNode = null;
  if (!last || last.kind === "menu") {
    replies = (
      <ul aria-label={t("qa.chat.topics")} className="flex flex-wrap gap-2">
        {catalogue.topics.map((topic) => (
          <li key={topic.topic}>
            <QuickReply onClick={() => choose({ kind: "topic", topic })}>{topicName(topic)}</QuickReply>
          </li>
        ))}
      </ul>
    );
  } else if (last.kind === "topic") {
    replies = (
      <>
        {questionList(topicName(last.topic), last.topic.questions)}
        {changeTopic}
      </>
    );
  } else if (finished) {
    const followups = answer.error ? [] : answer.followups.flatMap((f) => byId.get(f.id)?.question ?? []);
    const offered = new Set([last.question.id, ...followups.map((q) => q.id)]);
    replies = (
      <>
        {questionList(t("qa.followups"), followups)}
        {questionList(t("qa.chat.moreOn", { topic: topicName(last.topic) }), last.topic.questions.filter((q) => !offered.has(q.id)))}
        {changeTopic}
      </>
    );
  }

  return (
    <div
      className={cn(
        "flex flex-col overflow-hidden bg-muted/40",
        variant === "page" ? "h-[min(72vh,52rem)] min-h-[26rem] rounded-lg border" : "h-[min(60vh,34rem)] max-sm:h-auto max-sm:min-h-0 max-sm:flex-1",
      )}
    >
      <div ref={log} role="log" aria-label={t("qa.chat.conversation")} className={cn("flex-1 overflow-y-auto", variant === "page" ? "p-4" : "p-3")}>
        <ol className="space-y-3">
          <Message from="assistant">{t("qa.chat.greeting")}</Message>
          {steps.map((step, i) => (
            <Fragment key={i}>
              {step.kind === "topic" && (
                <>
                  <Message from="you">{topicName(step.topic)}</Message>
                  <Message from="assistant">{t("qa.chat.pickQuestion", { topic: topicName(step.topic) })}</Message>
                </>
              )}
              {step.kind === "menu" && (
                <>
                  <Message from="you">{t("qa.chat.changeTopic")}</Message>
                  <Message from="assistant">{t("qa.chat.pickTopic")}</Message>
                </>
              )}
              {step.kind === "question" && (
                <>
                  <Message from="you">{label(step.question)}</Message>
                  <Message from="assistant" wide>
                    <AnswerMessage answer={step.answer ?? answer} onShowTrace={onShowTrace} />
                  </Message>
                </>
              )}
            </Fragment>
          ))}
        </ol>
      </div>
      <div
        ref={repliesRef}
        role="group"
        aria-label={t("qa.chat.replies")}
        className={cn("space-y-3 border-t bg-background/70 p-3 empty:hidden", variant === "widget" && "max-h-44 overflow-y-auto")}
      >
        {replies}
      </div>
    </div>
  );
}

function QuickReply({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return (
    <Button variant="outline" size="sm" className="h-auto rounded-full py-1.5 text-start whitespace-normal" onClick={onClick}>
      {children}
    </Button>
  );
}

/** One chat message: the assistant's on the reading-start side, the RM's own on the other. */
function Message({ from, wide = false, children }: { from: "assistant" | "you"; wide?: boolean; children: ReactNode }) {
  const { t } = useTranslation();
  const mine = from === "you";
  return (
    <li className={cn("flex items-end gap-2", mine && "justify-end")}>
      {!mine && (
        <span className="grid size-7 shrink-0 place-items-center rounded-full bg-brand-dark text-white" aria-hidden="true">
          <Bot className="size-4" />
        </span>
      )}
      <div
        className={cn(
          "rounded-2xl px-4 py-2.5 text-sm shadow-xs",
          wide ? "w-full max-w-3xl" : "max-w-[80%]",
          mine ? "rounded-ee-sm bg-primary text-primary-foreground" : "rounded-es-sm border bg-background",
        )}
      >
        <span className="sr-only">{mine ? t("qa.chat.you") : t("qa.chat.assistant")} </span>
        {children}
      </div>
    </li>
  );
}

/** The assistant's answer: streamed text with citations, then its sources and trace (AS-3.2, AS-5.1). */
function AnswerMessage({ answer, onShowTrace }: { answer: Answer; onShowTrace: (traceId: string) => void }) {
  const { t } = useTranslation();
  const finished = answer.status === "done" || answer.status === "failed";
  return (
    <div className="space-y-3">
      <AnswerStream answer={answer} />
      {finished && answer.citations.length > 0 && (
        <div>
          <h3 className="text-xs font-semibold">{t("qa.sources")}</h3>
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
      {finished && answer.traceId && (
        <Button variant="link" size="sm" className="h-auto px-0" onClick={() => onShowTrace(answer.traceId!)}>
          <ListTree aria-hidden="true" />
          {t("trace.show")}
        </Button>
      )}
    </div>
  );
}
