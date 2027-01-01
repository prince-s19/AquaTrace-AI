"use client";

import { useLanguage } from "@/components/LanguageProvider";
import { CATEGORY_STYLES } from "@/lib/format";
import type { EvidenceGrade, RiskCategory } from "@/lib/types";

const BAND_CSS: Record<RiskCategory, { fg: string; bg: string }> = {
  CRITICAL: { fg: "var(--band-critical-fg)", bg: "var(--band-critical-bg)" },
  "VERY HIGH": { fg: "var(--band-vhigh-fg)", bg: "var(--band-vhigh-bg)" },
  HIGH: { fg: "var(--band-high-fg)", bg: "var(--band-high-bg)" },
  MODERATE: { fg: "var(--band-mod-fg)", bg: "var(--band-mod-bg)" },
  UNSCORED: { fg: "var(--band-unscored-fg)", bg: "var(--band-unscored-bg)" },
};

export function CategoryBadge({ category }: { category: RiskCategory }) {
  const { t } = useLanguage();
  const style = CATEGORY_STYLES[category];
  const css = BAND_CSS[category];
  const labelMap: Record<RiskCategory, string> = {
    CRITICAL: t.bandCritical,
    "VERY HIGH": t.bandVeryHigh,
    HIGH: t.bandHigh,
    MODERATE: t.bandModerate,
    UNSCORED: t.bandUnscored,
  };

  return (
    <span
      className="badge"
      style={{
        color: css.fg,
        backgroundColor: css.bg,
        borderColor: css.fg,
      }}
    >
      <span aria-hidden="true">{style.symbol}</span>
      <span>{labelMap[category]}</span>
    </span>
  );
}

export function GradeBadge({ grade }: { grade: EvidenceGrade }) {
  return (
    <span
      className={`grade-badge grade-badge-${grade}`}
      aria-label={`Evidence grade ${grade}`}
    >
      {grade}
    </span>
  );
}
