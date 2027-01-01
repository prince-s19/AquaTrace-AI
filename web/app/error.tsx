"use client";

import { useLanguage } from "@/components/LanguageProvider";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  const { t } = useLanguage();
  return (
    <section className="m3-card notice-box-error" role="alert">
      <h1>{t.errorTitle}</h1>
      <p>{t.errorBody}</p>
      <button type="button" className="m3-btn-filled" onClick={reset}>
        {t.tryAgain}
      </button>
    </section>
  );
}
