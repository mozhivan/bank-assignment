// Policy and product Q&A (US-3): the catalogue, one streamed answer, and its cited passages.
import { useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "@/lib/api";
import { postEvents } from "@/lib/sse";

export type Question = { id: string; question: string; label_ar: string; followups: string[] };
export type Topic = { topic: string; topic_ar: string; questions: Question[] };
export type Catalogue = { topics: Topic[] };

export type Citation = {
  marker: number;
  passage_id: string;
  doc_id: string;
  title: string;
  section: string;
  version: string;
  effective_date: string;
  quote: string;
};

export type Passage = Omit<Citation, "marker" | "quote"> & { status: string; text: string };

export type Answer = {
  questionId: string | null;
  status: "idle" | "streaming" | "done" | "failed";
  text: string;
  outcome: "answered" | "not_found" | null;
  citations: Citation[];
  followups: { id: string; question: string }[];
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
        const d = data as Record<string, never>;
        if (event === "token") update((a) => ({ text: a.text + (d.text as string) }));
        else if (event === "citations") update({ outcome: d.outcome, citations: d.citations });
        else if (event === "followups") update({ followups: d.questions });
        else if (event === "error") update({ error: { code: d.code, guardrail: d.guardrail }, text: "" });
        else if (event === "trace") update({ traceId: d.trace_id });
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
