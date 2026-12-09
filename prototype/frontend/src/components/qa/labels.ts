import { useTranslation } from "react-i18next";

import type { Question, Topic } from "@/lib/qa";

/** The question as the interface language shows it; the answer itself stays English (FR-111). */
export function useQuestionLabel() {
  const { i18n } = useTranslation();
  return (q: Pick<Question, "question" | "label_ar">) => (i18n.language === "ar" ? q.label_ar : q.question);
}

/** The topic's name in the interface language. */
export function useTopicName() {
  const { i18n } = useTranslation();
  return (topic: Pick<Topic, "topic" | "topic_ar">) => (i18n.language === "ar" ? topic.topic_ar : topic.topic);
}
