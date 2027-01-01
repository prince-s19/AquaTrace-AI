"use client";

import Link from "next/link";
import {
  animate,
  AnimatePresence,
  motion,
  MotionConfig,
  useInView,
  useReducedMotion,
  useScroll,
  useSpring,
  useTransform,
} from "motion/react";
import { useEffect, useRef, useState } from "react";

const SLIDE_DURATION_MS = 6500;

const HERO_SLIDES = [
  {
    src: "/images/landing-hero-ocean.jpg",
    alt: "Editorial hydrographic halftone illustration of river delta sediment plumes meeting the Bay of Bengal",
    label: "Delta plume study",
    pos: "68% center",
    panX: "-2%",
  },
  {
    src: "/images/landing-hero-shelf.jpg",
    alt: "Editorial high-altitude illustration of a tropical barrier lagoon and shallow turquoise coastal shelf",
    label: "Barrier lagoon shelf",
    pos: "72% center",
    panX: "2%",
  },
  {
    src: "/images/landing-delta-dither.jpg",
    alt: "Editorial risograph halftone illustration of winding mangrove river delta channels",
    label: "Mangrove channels",
    pos: "58% center",
    panX: "-1.5%",
  },
  {
    src: "/images/landing-current-blur.jpg",
    alt: "Editorial motion-blur illustration of deep ocean surface currents at dusk",
    label: "Ocean current study",
    pos: "center 46%",
    panX: "2%",
  },
];

export interface LandingDataProps {
  hasRelease: boolean;
  releaseVersion: string;
  latestMonth: string;
  freshnessLabel: string;
  siteCount: number;
  recordCount: number;
  coveragePct: number | null;
  fieldCount: number;
  stratumCounts: { label: string; count: number; accent?: boolean }[];
}

const EASE_OUT = [0.22, 1, 0.36, 1] as const;
const SPRING_TACTILE = { type: "spring" as const, stiffness: 380, damping: 28, mass: 0.8 };

function CountUpStat({
  value,
  suffix = "",
  hasRelease,
  delay = 0,
}: {
  value: number | null;
  suffix?: string;
  hasRelease: boolean;
  delay?: number;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.35 });
  const prefersReduced = useReducedMotion();
  const [display, setDisplay] = useState<number>(value ?? 0);

  useEffect(() => {
    if (!hasRelease || value === null) return;
    if (prefersReduced || value === 0) {
      setDisplay(value);
      return;
    }
    if (!inView) return;
    setDisplay(0);
    const controls = animate(0, value, {
      duration: 1.25,
      delay,
      ease: [0.16, 1, 0.3, 1],
      onUpdate: (latest) => setDisplay(Math.round(latest)),
    });
    return () => controls.stop();
  }, [hasRelease, value, inView, prefersReduced, delay]);

  if (!hasRelease || value === null) {
    return (
      <div ref={ref} className="landing-stat-num">
        —
      </div>
    );
  }

  const finalText = `${value}${suffix}`;
  return (
    <div ref={ref} className="landing-stat-num">
      <span className="sr-only">{finalText}</span>
      <span aria-hidden="true">
        {display}
        {suffix}
      </span>
    </div>
  );
}

const OBJECTIVES = [
  {
    num: "01",
    title: "Real satellite and river inputs",
    body: "No simulated arrays, synthetic baselines, or silent zero-fills. Missing cloudy months remain explicitly recorded with their reason.",
  },
  {
    num: "02",
    title: "Spatial validation honesty",
    body: "Models are evaluated across held-out coastal regions so performance is never inflated by leaking neighbouring shoreline points.",
  },
  {
    num: "03",
    title: "Visible uncertainty and grades",
    body: "Each site reports a 90% conformal interval alongside plain-English evidence grades (A, B, or C) and the reason behind any downgrade.",
  },
  {
    num: "04",
    title: "Accessible coastal screening",
    body: "Markers pair shape, colour, text, and grade letter with full keyboard navigation, WCAG 2.1 AA contrast, and downloadable CSV and GeoJSON records.",
  },
];

export function LandingPage({ data }: { data: LandingDataProps }) {
  const heroRef = useRef<HTMLElement>(null);
  const deltaRef = useRef<HTMLDivElement>(null);
  const closingRef = useRef<HTMLElement>(null);
  const prefersReduced = useReducedMotion();
  const [slideIdx, setSlideIdx] = useState(0);
  const [paused, setPaused] = useState(false);

  const isAutoPlaying = !paused && !prefersReduced;

  useEffect(() => {
    if (!isAutoPlaying) return;
    const id = window.setInterval(() => {
      setSlideIdx((prev) => (prev + 1) % HERO_SLIDES.length);
    }, SLIDE_DURATION_MS);
    return () => window.clearInterval(id);
  }, [isAutoPlaying]);

  const currentSlide = HERO_SLIDES[slideIdx];

  // Global scroll progress hairline
  const { scrollYProgress } = useScroll();
  const progressScale = useSpring(scrollYProgress, {
    stiffness: 220,
    damping: 32,
    restDelta: 0.001,
  });

  // Hero scroll-linked depth & tidal current blur drift
  const { scrollYProgress: heroProgress } = useScroll({
    target: heroRef,
    offset: ["start start", "end start"],
  });
  const heroArtY = useTransform(heroProgress, [0, 1], ["0%", "14%"]);
  const heroArtScale = useTransform(heroProgress, [0, 1], [1, 1.07]);
  const heroBlurX = useTransform(heroProgress, [0, 1], ["-4%", "10%"]);

  // Delta risograph plate parallax inside clipped rounded frame
  const { scrollYProgress: deltaProgress } = useScroll({
    target: deltaRef,
    offset: ["start end", "end start"],
  });
  const deltaImgY = useTransform(deltaProgress, [0, 1], ["-5%", "5%"]);

  // Closing horizon gentle zoom-out
  const { scrollYProgress: closingProgress } = useScroll({
    target: closingRef,
    offset: ["start end", "end start"],
  });
  const closingScale = useTransform(closingProgress, [0, 1], [1.09, 1]);

  return (
    <MotionConfig reducedMotion="user">
      <div className="landing-page">
        <motion.div
          className="landing-scroll-progress"
          style={{ scaleX: progressScale }}
          aria-hidden="true"
        />
        <div className="landing-grain" aria-hidden="true" />

        <header className="landing-nav">
          <Link href="/" className="landing-brand" aria-label="AquaTrace AI landing page">
            <motion.span
              className="landing-brand-mark"
              aria-hidden="true"
              whileHover={{ rotate: -6, scale: 1.06 }}
              whileTap={{ scale: 0.94 }}
              transition={SPRING_TACTILE}
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M2 12c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
                <path d="M2 17c2.5-3.5 5-3.5 7.5 0s5 3.5 7.5 0c1.3-1.8 2.6-2.5 5-2" />
              </svg>
            </motion.span>
            <span>AquaTrace AI</span>
          </Link>

          <nav className="landing-nav-links" aria-label="Landing navigation">
            <Link href="/methods/" className="landing-nav-link">
              Methods
            </Link>
            <Link href="/map/" className="landing-nav-link">
              Open Map
            </Link>
          </nav>
        </header>

        {/* 1. Full-bleed textured Hero with 4-scene Ken Burns slideshow & scroll-linked parallax */}
        <section ref={heroRef} className="landing-hero" aria-labelledby="landing-title">
          <motion.div
            className="landing-hero-slides"
            style={{ y: heroArtY, scale: heroArtScale }}
            aria-hidden="true"
          >
            <AnimatePresence mode="sync">
              <motion.img
                key={currentSlide.src}
                src={currentSlide.src}
                alt={currentSlide.alt}
                className="landing-hero-art"
                style={{ objectPosition: currentSlide.pos }}
                initial={{ opacity: 0, scale: 1.01, x: "0%" }}
                animate={{
                  opacity: 1,
                  scale: isAutoPlaying ? 1.09 : 1.01,
                  x: isAutoPlaying ? currentSlide.panX : "0%",
                }}
                exit={{ opacity: 0 }}
                transition={{
                  opacity: { duration: 1.35, ease: EASE_OUT },
                  scale: { duration: SLIDE_DURATION_MS / 1000 + 1.2, ease: "linear" },
                  x: { duration: SLIDE_DURATION_MS / 1000 + 1.2, ease: "linear" },
                }}
              />
            </AnimatePresence>
          </motion.div>
          <div className="landing-hero-scrim" aria-hidden="true" />
          <div className="landing-halftone-layer" aria-hidden="true" />
          <motion.div
            className="landing-motion-blur"
            style={{ x: heroBlurX }}
            aria-hidden="true"
          />

          <div className="landing-hero-inner">
            <motion.span
              className="landing-release-chip"
              initial={{ y: 12, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.45, ease: EASE_OUT }}
            >
              {data.hasRelease
                ? `${data.freshnessLabel} · ${data.latestMonth}`
                : "Ocean Edition · Bay of Bengal"}
            </motion.span>

            <motion.h1
              id="landing-title"
              className="landing-hero-title"
              initial={{ y: 18, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.55, delay: 0.05, ease: EASE_OUT }}
            >
              AquaTrace AI
            </motion.h1>

            <motion.p
              className="landing-hero-lead"
              initial={{ y: 16, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.55, delay: 0.12, ease: EASE_OUT }}
            >
              A reproducible coastal screening platform tracking river-plume and turbidity signals
              across 24 Bay of Bengal and Gulf of Mannar zones — paired with honest uncertainty
              intervals and verifiable Copernicus provenance.
            </motion.p>

            <motion.p
              className="landing-hero-note"
              initial={{ y: 14, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.18, ease: EASE_OUT }}
            >
              Sentinel-2 does not detect individual microplastic particles. Scores are relative proxy
              screening bands only, never beach, seafood, or regulatory safety advice.
            </motion.p>

            <motion.div
              className="landing-hero-actions"
              initial={{ y: 16, opacity: 1 }}
              animate={{ y: 0, opacity: 1 }}
              transition={{ duration: 0.5, delay: 0.24, ease: EASE_OUT }}
            >
              <motion.span
                whileHover={{ scale: 1.035, y: -2 }}
                whileTap={{ scale: 0.96 }}
                transition={SPRING_TACTILE}
                style={{ display: "inline-flex" }}
              >
                <Link href="/map/" className="landing-pill-cta">
                  Get Started
                </Link>
              </motion.span>
              <motion.span
                whileHover={{ scale: 1.025 }}
                whileTap={{ scale: 0.97 }}
                transition={SPRING_TACTILE}
                style={{ display: "inline-flex" }}
              >
                <Link href="/methods/" className="landing-secondary-link">
                  Read methodology
                </Link>
              </motion.span>
            </motion.div>
          </div>

          {/* Slideshow progress bars & accessible pause/play control */}
          <div className="landing-slide-controls" role="group" aria-label="Background ocean artwork slideshow">
            <span className="landing-slide-caption">
              {currentSlide.label} · Illustration
            </span>
            <div className="landing-slide-dots">
              {HERO_SLIDES.map((slide, idx) => (
                <button
                  key={slide.src}
                  type="button"
                  className="landing-slide-bar"
                  aria-label={`Show slide ${idx + 1}: ${slide.label}`}
                  aria-pressed={idx === slideIdx}
                  onClick={() => setSlideIdx(idx)}
                >
                  <span
                    className={
                      idx === slideIdx && isAutoPlaying
                        ? "landing-slide-bar-fill landing-slide-bar-fill-active"
                        : idx === slideIdx
                          ? "landing-slide-bar-fill landing-slide-bar-fill-static"
                          : "landing-slide-bar-fill"
                    }
                  />
                </button>
              ))}
            </div>
            <button
              type="button"
              className="landing-slide-pause"
              aria-label={isAutoPlaying ? "Pause background slideshow" : "Play background slideshow"}
              onClick={() => setPaused((p) => !p)}
            >
              {isAutoPlaying ? (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <rect x="6" y="4" width="4" height="16" rx="1" />
                  <rect x="14" y="4" width="4" height="16" rx="1" />
                </svg>
              ) : (
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <polygon points="6 4 20 12 6 20 6 4" />
                </svg>
              )}
            </button>
          </div>
        </section>

        {/* Bayer 4x4 ordered dither transition */}
        <div className="landing-dither-edge" aria-hidden="true" />

        {/* 2. Project Details & Core Objectives */}
        <section className="landing-section" aria-labelledby="objectives-heading">
          <div className="landing-overview-grid">
            <motion.div
              initial={{ y: 20, opacity: 1 }}
              whileInView={{ y: 0, opacity: 1 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.5, ease: EASE_OUT }}
            >
              <h2 id="objectives-heading" className="landing-h2">
                Built for evidence before headlines
              </h2>
              <p className="landing-body-lg">
                Most coastal dashboards hide gaps behind smooth colours. AquaTrace AI combines real
                Copernicus Sentinel-2 L2A imagery, GloFAS v4.0 river discharge, and ERA5 weather
                reanalysis to rank where coastal accumulation conditions merit attention first — while
                exposing every missing scene, lag window, and model limit right next to the number.
              </p>
              <p className="landing-body-lg">
                Every raw file keeps a SHA256 provenance receipt, every model run happens inside
                Google Colab rather than a laptop or CI job, and a blocking release gate stops any
                unverified output before publication.
              </p>
            </motion.div>

            <ol className="landing-objectives" aria-label="Project objectives">
              {OBJECTIVES.map((obj, idx) => (
                <motion.li
                  key={obj.num}
                  className="landing-objective"
                  initial={{ x: 18, y: 10, opacity: 1 }}
                  whileInView={{ x: 0, y: 0, opacity: 1 }}
                  viewport={{ once: true, amount: 0.15 }}
                  whileHover={{ x: 6 }}
                  transition={{
                    duration: 0.42,
                    delay: idx * 0.06,
                    ease: EASE_OUT,
                  }}
                >
                  <motion.span
                    className="landing-obj-num"
                    aria-hidden="true"
                    whileHover={{ scale: 1.08 }}
                    transition={SPRING_TACTILE}
                  >
                    {obj.num}
                  </motion.span>
                  <div>
                    <h3>{obj.title}</h3>
                    <p>{obj.body}</p>
                  </div>
                </motion.li>
              ))}
            </ol>
          </div>
        </section>

        {/* 3. Deep Teal Halftone Release Numbers Band */}
        <motion.section
          className="landing-stats-band"
          aria-labelledby="release-snapshot-heading"
          initial={{ y: 24, opacity: 1 }}
          whileInView={{ y: 0, opacity: 1 }}
          viewport={{ once: true, amount: 0.18 }}
          transition={{ duration: 0.55, ease: EASE_OUT }}
        >
          <h2 id="release-snapshot-heading" className="landing-h2" style={{ color: "#ffffff" }}>
            Current verified release
          </h2>
          <div className="landing-stats-grid">
            {[
              {
                value: data.hasRelease ? data.siteCount : null,
                suffix: "",
                label: "Verified Bay of Bengal & Gulf of Mannar sites",
              },
              {
                value: data.hasRelease ? data.recordCount : null,
                suffix: "",
                label: "Monthly site records across the 2025 study window",
              },
              {
                value: data.hasRelease && data.coveragePct !== null ? data.coveragePct : null,
                suffix: "%",
                label: "Nominal conformal prediction interval coverage",
              },
              {
                value: data.hasRelease ? data.fieldCount : null,
                suffix: "",
                label: "Field-calibrated rows (Level 0 proxy stage today)",
              },
            ].map((item, idx) => (
              <motion.div
                key={item.label}
                initial={{ y: 14, opacity: 1 }}
                whileInView={{ y: 0, opacity: 1 }}
                viewport={{ once: true, amount: 0.25 }}
                transition={{ duration: 0.4, delay: idx * 0.06, ease: EASE_OUT }}
              >
                <CountUpStat
                  value={item.value}
                  suffix={item.suffix}
                  hasRelease={data.hasRelease}
                  delay={idx * 0.08}
                />
                <div className="landing-stat-label">{item.label}</div>
              </motion.div>
            ))}
          </div>
          {data.hasRelease && (
            <div className="landing-stats-meta">
              Release {data.releaseVersion} · Latest composite {data.latestMonth} · Real Copernicus data
            </div>
          )}
        </motion.section>

        {/* 4. Risograph Delta Art & 5 Coastal Strata */}
        <section className="landing-section" aria-labelledby="strata-heading">
          <div className="landing-delta-grid">
            <div ref={deltaRef} className="landing-delta-frame">
              <motion.img
                src="/images/landing-delta-dither.jpg"
                alt="Risograph halftone aerial artwork of winding mangrove river delta channels and terracotta sediment eddies"
                style={{ y: deltaImgY, scale: 1.1 }}
              />
            </div>
            <motion.div
              initial={{ y: 20, opacity: 1 }}
              whileInView={{ y: 0, opacity: 1 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.5, ease: EASE_OUT }}
            >
              <h2 id="strata-heading" className="landing-h2">
                Five distinct coastal settings
              </h2>
              <p className="landing-body-lg">
                Rather than sampling only easy beaches, the monitoring network spans river plumes,
                tidal lagoons, mangrove channels, urban harbours, and rural open shorelines so
                regional differences remain visible.
              </p>
              <ul className="landing-strata-list" aria-label="Coastal strata breakdown">
                {data.stratumCounts.map((s) => (
                  <motion.li
                    key={s.label}
                    className={
                      s.accent ? "landing-strata-chip landing-strata-chip-accent" : "landing-strata-chip"
                    }
                    whileHover={{ y: -3, scale: 1.04 }}
                    whileTap={{ scale: 0.96 }}
                    transition={SPRING_TACTILE}
                  >
                    {s.label} ({s.count})
                  </motion.li>
                ))}
              </ul>
              <p className="landing-body-lg" style={{ fontSize: "0.98rem" }}>
                Sites with persistent cloud cover or outside-range river discharge stay inside the
                atlas with an explicit grade downgrade instead of being silently dropped.
              </p>
            </motion.div>
          </div>
        </section>

        {/* 5. Motion Blur Current Horizon Closing Band */}
        <section ref={closingRef} className="landing-closing" aria-labelledby="closing-heading">
          <motion.img
            src="/images/landing-current-blur.jpg"
            alt="Minimalist long-exposure ocean surface currents swept with horizontal motion blur under a warm dusk horizon"
            className="landing-closing-art"
            style={{ scale: closingScale }}
          />
          <div className="landing-closing-scrim" aria-hidden="true" />
          <div className="landing-closing-halftone" aria-hidden="true" />

          <div className="landing-closing-inner">
            <h2 id="closing-heading">Inspect every site, month, and interval</h2>
            <p>
              Open the interactive Coastal risk map to compare shorelines, filter by stratum or
              evidence grade, check dataset status, and download SHA256-verified results.
            </p>
            <div className="landing-hero-actions">
              <motion.span
                whileHover={{ scale: 1.035, y: -2 }}
                whileTap={{ scale: 0.96 }}
                transition={SPRING_TACTILE}
                style={{ display: "inline-flex" }}
              >
                <Link href="/map/" className="landing-pill-cta">
                  Get Started
                </Link>
              </motion.span>
              <motion.span
                whileHover={{ scale: 1.025 }}
                whileTap={{ scale: 0.97 }}
                transition={SPRING_TACTILE}
                style={{ display: "inline-flex" }}
              >
                <Link href="/downloads/" className="landing-secondary-link">
                  Downloads
                </Link>
              </motion.span>
            </div>
          </div>
        </section>

        <footer className="landing-footer-line">
          <div className="landing-footer-top">
            <span>
              <strong>AquaTrace AI: Ocean Edition</strong>
            </span>
            <nav className="landing-footer-links" aria-label="Landing footer links">
              <Link href="/map/">Map</Link>
              <Link href="/methods/">Methods &amp; limits</Link>
              <Link href="/downloads/">Downloads</Link>
              <Link href="/status/">Status</Link>
              <a
                href="https://github.com/prince-s19/AquaTrace-AI"
                target="_blank"
                rel="noopener noreferrer"
              >
                GitHub
              </a>
            </nav>
          </div>
          <p className="landing-crafted">
            Crafted with{" "}
            <span className="landing-heart" role="img" aria-label="love">
              ♥
            </span>{" "}
            by{" "}
            <a
              href="https://buildbyprince.framer.website/"
              target="_blank"
              rel="noopener noreferrer"
            >
              Prince &amp; Team
            </a>
          </p>
        </footer>
      </div>
    </MotionConfig>
  );
}
