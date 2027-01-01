"use client";

import { useState } from "react";
import { useLanguage } from "@/components/LanguageProvider";

export function CopyChecksumButton({ value }: { value: string }) {
  const { t } = useLanguage();
  const [copied, setCopied] = useState(false);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      // Fallback: no-op if clipboard API is denied in restricted browser contexts.
    }
    setCopied(true);
    window.setTimeout(() => setCopied(false), 2000);
  }

  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.45rem" }}>
      <button
        type="button"
        className="m3-btn-outlined no-print"
        onClick={handleCopy}
        style={{ minHeight: "30px", padding: "0.15rem 0.65rem", fontSize: "0.78rem" }}
      >
        {copied ? t.copiedConfirm : t.copyChecksum}
      </button>
      <span className="sr-only" aria-live="polite">
        {copied ? t.copiedConfirm : ""}
      </span>
    </span>
  );
}
