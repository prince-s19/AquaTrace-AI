"use client";

import { useLanguage } from "@/components/LanguageProvider";

export function HomeIntroText() {
  const { t } = useLanguage();
  return (
    <>
      <h1>{t.homeTitle}</h1>
      <p className="lead">{t.homeLead}</p>
    </>
  );
}
