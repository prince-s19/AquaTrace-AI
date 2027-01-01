"use client";

import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { CustomEase } from "gsap/CustomEase";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useRef } from "react";
import { useLanguage } from "@/components/LanguageProvider";
import { M3_EASE_EMPHASIZED, MOTION_DURATION, prefersReducedMotion } from "@/lib/motion";

export function PipelineStages({ fallbackLabel }: { fallbackLabel?: boolean }) {
  const { t } = useLanguage();
  const containerRef = useRef<HTMLElement | null>(null);

  const stages = [
    t.stage1,
    t.stage2,
    t.stage3,
    t.stage4,
    t.stage5,
    t.stage6,
    t.stage7,
    t.stage8,
    t.stage9,
    t.stage10,
    t.stage11,
  ];

  useGSAP(
    () => {
      if (prefersReducedMotion()) return;
      gsap.registerPlugin(ScrollTrigger, CustomEase);
      const ease = CustomEase.create("atlasEmphasized", M3_EASE_EMPHASIZED);
      const cards = gsap.utils.toArray<HTMLElement>(".pipeline-stage");
      // Never lower opacity below 1 so WCAG 2.1 AA contrast holds at every scroll position!
      gsap.from(cards, {
        y: 12,
        duration: MOTION_DURATION.enter,
        stagger: 0.03,
        ease,
        clearProps: "transform",
        scrollTrigger: {
          trigger: containerRef.current,
          start: "top 90%",
          once: true,
        },
      });
    },
    { scope: containerRef },
  );

  return (
    <section
      ref={containerRef}
      aria-labelledby="pipeline-stages-heading"
      style={{ marginTop: "2rem" }}
    >
      <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "0.75rem" }}>
        <h2 id="pipeline-stages-heading" style={{ margin: 0 }}>
          {t.pipelineTitle}
        </h2>
        {fallbackLabel && <span className="stale-chip">{t.methodFallbackBadge}</span>}
      </div>
      <p className="lead" style={{ marginTop: "0.4rem" }}>
        {t.pipelineSubtitle}
      </p>

      <ol className="pipeline-grid" style={{ listStyle: "none", padding: 0, margin: "0.85rem 0 0" }}>
        {stages.map((label, idx) => (
          <li key={idx} className="pipeline-stage">
            <span className="pipeline-stage-num tabular">{idx + 1}</span>
            <div style={{ fontSize: "0.92rem", fontWeight: 500 }}>{label}</div>
          </li>
        ))}
      </ol>
    </section>
  );
}
