// react-i18next setup (plan §8, FR-110). English is the default; the choice is kept in
// localStorage, and every change sets <html lang dir> so the whole layout mirrors.
import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import ar from "./ar.json";
import en from "./en.json";

export const LANGUAGES = { en: "ltr", ar: "rtl" } as const;
export type Language = keyof typeof LANGUAGES;
export const STORAGE_KEY = "rm-assistant.language";

function storedLanguage(): Language {
  const value = typeof localStorage === "undefined" ? null : localStorage.getItem(STORAGE_KEY);
  return value === "ar" ? "ar" : "en";
}

export function applyLanguage(language: Language): void {
  document.documentElement.lang = language;
  document.documentElement.dir = LANGUAGES[language];
}

i18n.on("languageChanged", (language) => {
  const lang: Language = language === "ar" ? "ar" : "en";
  applyLanguage(lang);
  localStorage.setItem(STORAGE_KEY, lang);
});

void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, ar: { translation: ar } },
  lng: storedLanguage(),
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});
applyLanguage(storedLanguage());

export default i18n;
