"use client";

import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { DrawSVGPlugin } from "gsap/DrawSVGPlugin";
import { useRef } from "react";
import { MOTION_DURATION, prefersReducedMotion } from "@/lib/motion";

interface IntervalRingProps {
  score: number | null;
  low: number | null;
  high: number | null;
  label: string;
}

export function IntervalRing({ score, low, high, label }: IntervalRingProps) {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const scaleMax = 0.25;
  const clampedLow = low !== null ? Math.max(0, Math.min(1, low / scaleMax)) : 0;
  const clampedHigh = high !== null ? Math.max(0, Math.min(1, high / scaleMax)) : 0;
  const clampedScore = score !== null ? Math.max(0, Math.min(1, score / scaleMax)) : 0;

  useGSAP(
    () => {
      if (prefersReducedMotion() || low === null || high === null) return;
      gsap.registerPlugin(DrawSVGPlugin);
      gsap.from(".interval-arc", {
        drawSVG: "0%",
        duration: MOTION_DURATION.enter,
        ease: "power2.out",
      });
    },
    { scope: svgRef, dependencies: [low, high] },
  );

  if (score === null || low === null || high === null) {
    return null;
  }

  const x1 = 10 + clampedLow * 180;
  const x2 = 10 + clampedHigh * 180;
  const xs = 10 + clampedScore * 180;

  return (
    <svg
      ref={svgRef}
      viewBox="0 0 200 28"
      width="100%"
      height="28"
      role="img"
      aria-label={label}
      style={{ display: "block", marginTop: "0.4rem" }}
    >
      <line x1="10" y1="14" x2="190" y2="14" stroke="var(--md-sys-color-surface-container-highest)" strokeWidth="8" strokeLinecap="round" />
      <line
        className="interval-arc"
        x1={x1}
        y1="14"
        x2={Math.max(x1 + 2, x2)}
        y2="14"
        stroke="var(--md-sys-color-primary)"
        strokeWidth="8"
        strokeLinecap="round"
        opacity="0.45"
      />
      <circle cx={xs} cy="14" r="6" fill="var(--md-sys-color-primary)" stroke="var(--md-sys-color-surface-container-lowest)" strokeWidth="2" />
    </svg>
  );
}
