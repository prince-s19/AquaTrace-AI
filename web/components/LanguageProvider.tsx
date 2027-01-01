"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { MESSAGES, type Locale } from "@/lib/i18n";

interface LanguageContextValue {
  locale: Locale;
  t: (typeof MESSAGES)[Locale];
  setLocale: (next: Locale) => void;
  toggleLocale: () => void;
}

const LanguageContext = createContext<LanguageContextValue>({
  locale: "en",
  t: MESSAGES.en,
  setLocale: () => {},
  toggleLocale: () => {},
});

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>("en");
  const [announcement, setAnnouncement] = useState<string>("");

  useEffect(() => {
    const saved = window.localStorage.getItem("aquatrace_locale");
    if (saved === "ta" || saved === "en") {
      setLocaleState(saved);
      document.documentElement.lang = saved;
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
    window.localStorage.setItem("aquatrace_locale", locale);
  }, [locale]);

  function setLocale(next: Locale) {
    const savedY = window.scrollY;
    setLocaleState(next);
    setAnnouncement(next === "ta" ? "மொழி தமிழுக்கு மாற்றப்பட்டது" : "Language switched to English");
    requestAnimationFrame(() => {
      window.scrollTo({ top: savedY, behavior: "instant" as ScrollBehavior });
    });
  }

  function toggleLocale() {
    setLocale(locale === "en" ? "ta" : "en");
  }

  return (
    <LanguageContext.Provider value={{ locale, t: MESSAGES[locale], setLocale, toggleLocale }}>
      {children}
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {announcement}
      </div>
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}
