import { createContext, useContext, useState, type Dispatch, type ReactNode, type SetStateAction } from "react";

import { useAnswer, type Answer, type Question, type Topic } from "@/lib/qa";

/** What the RM chose, in order. A question's answer is null while it is the live one. */
export type Step =
  | { kind: "topic"; topic: Topic }
  | { kind: "menu" }
  | { kind: "question"; question: Question; topic: Topic; answer: Answer | null };

type Conversation = {
  steps: Step[];
  setSteps: Dispatch<SetStateAction<Step[]>>;
  answer: Answer;
  ask: (questionId: string) => void;
};

const ConversationContext = createContext<Conversation | null>(null);

/** One Q&A conversation for the session, shared by the Q&A page and the chat widget (FR-020),
 *  so it carries on, and a streaming answer keeps streaming, as the RM moves between pages. */
export function QaConversationProvider({ children }: { children: ReactNode }) {
  const [steps, setSteps] = useState<Step[]>([]);
  const { answer, ask } = useAnswer();
  return <ConversationContext.Provider value={{ steps, setSteps, answer, ask }}>{children}</ConversationContext.Provider>;
}

export function useQaConversation(): Conversation {
  const conversation = useContext(ConversationContext);
  if (!conversation) throw new Error("useQaConversation needs a QaConversationProvider");
  return conversation;
}
