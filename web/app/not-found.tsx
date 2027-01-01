"use client";

import Link from "next/link";
import { useLanguage } from "@/components/LanguageProvider";

export default function NotFoundPage() {
  const { t } = useLanguage();
  return (
    <section className="m3-card">
      <h1>{t.notFoundTitle}</h1>
      <p>{t.notFoundBody}</p>
      <Link href="/" className="m3-btn-filled">
        {t.backToMap}
      </Link>
    </section>
  );
}
