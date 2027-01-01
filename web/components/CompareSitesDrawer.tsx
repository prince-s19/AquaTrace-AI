"use client";

import { useState } from "react";
import { CategoryBadge, GradeBadge } from "@/components/RiskBadge";
import { useLanguage } from "@/components/LanguageProvider";
import { formatInterval, formatScore } from "@/lib/format";
import type { ResultRecord, SiteFeature } from "@/lib/types";

interface CompareSitesDrawerProps {
  siteA: SiteFeature;
  siteB: SiteFeature;
  recA: ResultRecord | undefined;
  recB: ResultRecord | undefined;
  onClose: () => void;
}

export function CompareSitesDrawer({
  siteA,
  siteB,
  recA,
  recB,
  onClose,
}: CompareSitesDrawerProps) {
  const { t } = useLanguage();
  const [splitPct, setSplitPct] = useState(50);

  function handleKeyDown(ev: React.KeyboardEvent<HTMLInputElement>) {
    if (ev.key === "Home") {
      ev.preventDefault();
      setSplitPct(25);
    } else if (ev.key === "End") {
      ev.preventDefault();
      setSplitPct(75);
    }
  }

  return (
    <section className="compare-box" aria-labelledby="compare-heading">
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: "0.5rem", alignItems: "center", marginBottom: "0.75rem" }}>
        <h2 id="compare-heading" style={{ margin: 0, fontSize: "1.1rem" }}>
          {t.compareTitle}: {siteA.properties.name} vs {siteB.properties.name}
        </h2>
        <button type="button" className="m3-btn-outlined" onClick={onClose}>
          {t.compareClose}
        </button>
      </div>

      <div
        className="compare-split"
        style={{ gridTemplateColumns: `${splitPct}% ${100 - splitPct}%` }}
      >
        <div className="compare-pane">
          <strong style={{ display: "block", marginBottom: "0.35rem" }}>
            {siteA.properties.name}
          </strong>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "0.5rem" }}>
            <CategoryBadge category={recA?.category ?? "UNSCORED"} />
            <GradeBadge grade={recA?.evidence_grade ?? siteA.properties.evidence_grade} />
          </div>
          <div className="tabular" style={{ fontWeight: 700, fontSize: "1.15rem" }}>
            {formatScore(recA?.score)}
          </div>
          <div className="tabular" style={{ fontSize: "0.85rem", color: "var(--md-sys-color-on-surface-variant)" }}>
            {formatInterval(recA?.interval_low ?? null, recA?.interval_high ?? null)}
          </div>
        </div>

        <div className="compare-pane compare-pane-b">
          <strong style={{ display: "block", marginBottom: "0.35rem" }}>
            {siteB.properties.name}
          </strong>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginBottom: "0.5rem" }}>
            <CategoryBadge category={recB?.category ?? "UNSCORED"} />
            <GradeBadge grade={recB?.evidence_grade ?? siteB.properties.evidence_grade} />
          </div>
          <div className="tabular" style={{ fontWeight: 700, fontSize: "1.15rem" }}>
            {formatScore(recB?.score)}
          </div>
          <div className="tabular" style={{ fontSize: "0.85rem", color: "var(--md-sys-color-on-surface-variant)" }}>
            {formatInterval(recB?.interval_low ?? null, recB?.interval_high ?? null)}
          </div>
        </div>
      </div>

      <div className="compare-handle-bar">
        <label htmlFor="compare-split-slider" style={{ display: "block", fontSize: "0.84rem", color: "var(--md-sys-color-on-surface-variant)" }}>
          {t.compareHint}
        </label>
        <input
          id="compare-split-slider"
          className="m3-slider"
          type="range"
          min={25}
          max={75}
          step={5}
          value={splitPct}
          onChange={(e) => setSplitPct(Number(e.target.value))}
          onKeyDown={handleKeyDown}
          aria-valuetext={`${splitPct}% width for ${siteA.properties.name}`}
        />
      </div>
    </section>
  );
}
