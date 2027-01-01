"use client";

import { useLanguage } from "@/components/LanguageProvider";

export function HomeIntroText({ cutpoints }: { cutpoints?: { p25: number; p50: number; p75: number } }) {
  const { t } = useLanguage();
  return (
    <>
      <h1>{t.homeTitle}</h1>
      <div className="claim-pair">
        <div className="notice-box" style={{ marginBottom: 0 }}>
          {t.homeShows}
        </div>
        <div className="notice-box notice-box-warn" style={{ marginBottom: 0 }}>
          {t.homeCannotShow}
        </div>
      </div>
      <div className="notice-box" role="note" style={{ marginBottom: "1rem" }}>
        <strong>{t.howToReadTitle}</strong>{" "}
        {cutpoints && (
          <span className="tabular">
            ({cutpoints.p25.toFixed(3)}, {cutpoints.p50.toFixed(3)}, {cutpoints.p75.toFixed(3)}){" "}
          </span>
        )}
        {t.howToReadBody}
      </div>
    </>
  );
}
