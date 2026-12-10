// Policy and product Q&A (US-3): the catalogue, one streamed answer, and its cited passages.
import { useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import type { Schemas } from "@/lib/schemas";
import { postEvents } from "@/lib/sse";

export type Question = Schemas["CatalogueQuestion"];
export type Topic = Schemas["CatalogueTopic"];
export type Catalogue = Schemas["Catalogue"];
export type Citation = Schemas["Citation"];
export type Passage = Schemas["Passage"];

export type Answer = {
  questionId: string | null;
  status: "idle" | "streaming" | "done" | "failed";
  text: string;
  outcome: Schemas["CitationsEvent"]["outcome"] | null;
  citations: Citation[];
  followups: Schemas["FollowupQuestion"][];
  /** A guardrail block or a failure: shown instead of an answer (AS-3.5, AS-3.8). */
  error: { code: string; guardrail?: string } | null;
  traceId: string | null;
};

const IDLE: Answer = { questionId: null, status: "idle", text: "", outcome: null, citations: [], followups: [], error: null, traceId: null };

export function useCatalogue() {
  return useQuery({ queryKey: ["qa-catalogue"], queryFn: () => api<Catalogue>("/qa/questions"), staleTime: Infinity });
}

export function usePassage(passageId: string, enabled: boolean) {
  return useQuery({
    queryKey: ["passage", passageId],
    queryFn: () => api<Passage>(`/qa/passages/${encodeURIComponent(passageId)}`),
    enabled,
    staleTime: Infinity,
  });
}

/** Asks one question at a time; asking another stops the answer still streaming (FR-027). */
export function useAnswer() {
  const [answer, setAnswer] = useState<Answer>(IDLE);
  const running = useRef<AbortController | null>(null);

  useEffect(() => () => running.current?.abort(), []);

  const ask = useCallback((questionId: string) => {
    running.current?.abort();
    const controller = new AbortController();
    running.current = controller;
    setAnswer({ ...IDLE, questionId, status: "streaming" });
    const update = (change: Partial<Answer> | ((a: Answer) => Partial<Answer>)) =>
      !controller.signal.aborted && setAnswer((a) => ({ ...a, ...(typeof change === "function" ? change(a) : change) }));

    postEvents(
      "/qa/ask",
      { question_id: questionId },
      (event, data) => {
        // Each event's payload is the schema of the same name (`QaEvent` in the API schema).
        if (event === "token") {
          const { text } = data as Schemas["TokenEvent"];
          update((a) => ({ text: a.text + text }));
        } else if (event === "citations") {
          const { outcome, citations } = data as Schemas["CitationsEvent"];
          update({ outcome, citations });
        } else if (event === "followups") update({ followups: (data as Schemas["FollowupsEvent"]).questions });
        else if (event === "error") {
          const { code, guardrail } = data as Schemas["ErrorEvent"];
          update({ error: { code, guardrail: guardrail ?? undefined }, text: "" });
        } else if (event === "trace") update({ traceId: (data as Schemas["TraceEvent"]).trace_id });
      },
      controller.signal,
    )
      .then(() => update((a) => ({ status: a.error ? "failed" : "done" })))
      .catch((error: unknown) => {
        if (!controller.signal.aborted) update({ status: "failed", error: { code: error instanceof Error ? error.name : "error" } });
      });
  }, []);

  return { answer, ask };
}
