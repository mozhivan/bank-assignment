import { useTranslation } from "react-i18next";

import type { Catalogue, Question } from "@/lib/qa";
import { cn } from "@/lib/utils";

/** The question as the interface language shows it; the answer itself stays English (FR-111). */
export function useQuestionLabel() {
  const { i18n } = useTranslation();
  return (q: Pick<Question, "question" | "label_ar">) => (i18n.language === "ar" ? q.label_ar : q.question);
}

/** The predefined questions grouped by topic (AS-3.1, FR-020). There is no free-text input (FR-021). */
export function QuestionPicker({ catalogue, current, onAsk }: { catalogue: Catalogue; current: string | null; onAsk: (id: string) => void }) {
  const { t, i18n } = useTranslation();
  const label = useQuestionLabel();
  return (
    <nav aria-label={t("qa.pickerLabel")} className="space-y-4">
      {catalogue.topics.map((topic) => {
        const name = i18n.language === "ar" ? topic.topic_ar : topic.topic;
        return (
          <section key={topic.topic}>
            <h2 className="mb-1 text-sm font-semibold text-brand-dark">{name}</h2>
            <ul aria-label={name} className="space-y-1">
              {topic.questions.map((q) => (
                <li key={q.id}>
                  <button
                    type="button"
                    onClick={() => onAsk(q.id)}
                    aria-current={q.id === current ? "true" : undefined}
                    className={cn(
                      "w-full rounded-md px-2 py-1.5 text-start text-sm hover:bg-accent",
                      q.id === current && "bg-accent font-medium text-primary",
                    )}
                  >
                    {label(q)}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </nav>
  );
}
