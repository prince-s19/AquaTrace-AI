"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { MESSAGES, type Locale } from "@/lib/i18n";

interface LanguageContextValue {
  locale: Locale;
  t: (typeof MESSAGES)[Locale];
  toggleLocale: () => void;
}

const LanguageContext = createContext<LanguageContextValue>({
  locale: "en",
  t: MESSAGES.en,
  toggleLocale: () => {},
});

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocale] = useState<Locale>("en");

  useEffect(() => {
    const saved = window.localStorage.getItem("aquatrace_locale");
    if (saved === "ta" || saved === "en") {
      setLocale(saved);
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
    window.localStorage.setItem("aquatrace_locale", locale);
  }, [locale]);

  function toggleLocale() {
    setLocale((prev) => (prev === "en" ? "ta" : "en"));
  }

  return (
    <LanguageContext.Provider value={{ locale, t: MESSAGES[locale], toggleLocale }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}
