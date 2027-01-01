"use client";

import { useGSAP } from "@gsap/react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useRef } from "react";
import { prefersReducedMotion } from "@/lib/motion";

export function MethodsProgressBar() {
  const fillRef = useRef<HTMLDivElement | null>(null);

  useGSAP(() => {
    if (prefersReducedMotion() || !fillRef.current) return;
    gsap.registerPlugin(ScrollTrigger);
    gsap.fromTo(
      fillRef.current,
      { scaleX: 0 },
      {
        scaleX: 1,
        ease: "none",
        scrollTrigger: {
          trigger: document.body,
          start: "top top",
          end: "bottom bottom",
          scrub: true,
        },
      },
    );
  });

  return (
    <div className="methods-progress-track no-print" aria-hidden="true">
      <div ref={fillRef} className="methods-progress-fill" style={{ transform: "scaleX(1)" }} />
    </div>
  );
}
