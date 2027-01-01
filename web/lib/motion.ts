/** Motion timing constants aligned with Material Design 3 & DEC-048/049.
 * GSAP plugins are NEVER registered globally here — each client module registers only what it uses.
 */

export const MOTION_DURATION = {
  fast: 0.15,
  base: 0.28,
  enter: 0.45,
} as const;

export const M3_EASE_EMPHASIZED = "M0,0 C0.05,0.7 0.1,1 1,1";
export const M3_EASE_STANDARD = "M0,0 C0.2,0 0,1 1,1";

export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined") return true;
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
