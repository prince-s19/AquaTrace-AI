import { CATEGORY_STYLES } from "@/lib/format";
import type { EvidenceGrade, RiskCategory } from "@/lib/types";

export function CategoryBadge({ category }: { category: RiskCategory }) {
  const style = CATEGORY_STYLES[category];
  return (
    <span
      className="badge"
      style={{
        color: style.color,
        backgroundColor: style.bgTint,
        borderColor: style.color,
      }}
    >
      <span aria-hidden="true">{style.symbol}</span>
      <span>{style.label}</span>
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
