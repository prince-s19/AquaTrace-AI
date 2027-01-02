"use client";

import { motion, MotionConfig, useScroll, useSpring } from "motion/react";
import { usePathname } from "next/navigation";
import { BeaconChat } from "@/components/BeaconChat";
import { ScreenContextProvider } from "@/components/ScreenContextProvider";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";

const EASE_OUT = [0.22, 1, 0.36, 1] as const;

export function AppShell({
  children,
  hasRelease,
  freshnessLabel,
  releaseVersion,
  latestMonth,
  stale,
  ageDays,
}: {
  children: React.ReactNode;
  hasRelease: boolean;
  freshnessLabel: string;
  releaseVersion: string;
  latestMonth: string;
  stale: boolean;
  ageDays: number;
}) {
  const pathname = usePathname() || "/";
  const isLanding = pathname === "/";

  const { scrollYProgress } = useScroll();
  const progressScale = useSpring(scrollYProgress, {
    stiffness: 220,
    damping: 32,
    restDelta: 0.001,
  });

  if (isLanding) {
    return (
      <MotionConfig reducedMotion="user">
        <ScreenContextProvider>
          <div className="landing-shell">
            <a href="#main-content" className="skip-link no-print">
              Skip to main content
            </a>
            <main id="main-content">{children}</main>
            <BeaconChat releaseVersion={releaseVersion} latestMonth={latestMonth} />
          </div>
        </ScreenContextProvider>
      </MotionConfig>
    );
  }

  return (
    <MotionConfig reducedMotion="user">
      <ScreenContextProvider>
        <div className="m3-shell">
          <motion.div
            className="app-scroll-progress no-print"
            style={{ scaleX: progressScale }}
            aria-hidden="true"
          />
          <div className="app-grain-overlay no-print" aria-hidden="true" />
          <SiteHeader
            hasRelease={hasRelease}
            freshnessLabel={freshnessLabel}
            releaseVersion={releaseVersion}
            latestMonth={latestMonth}
            stale={stale}
            ageDays={ageDays}
          />
          <div className="m3-main-wrap">
            <motion.main
              key={pathname}
              id="main-content"
              initial={{ y: 10, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.34, ease: EASE_OUT }}
            >
              {children}
            </motion.main>
            <SiteFooter />
          </div>
          <BeaconChat releaseVersion={releaseVersion} latestMonth={latestMonth} />
        </div>
      </ScreenContextProvider>
    </MotionConfig>
  );
}
