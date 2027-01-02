"use client";

import {
  AI_BOT_MOTIONS,
  AiBotAvatar,
  type AiBotActivity,
  type AiBotEmotion,
  type AiBotMotion,
} from "@aicss/react/ai-bot-avatar";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { FormattedMessage } from "@/components/FormattedMessage";
import { useLanguage } from "@/components/LanguageProvider";
import { deriveRouteKey, useScreenContextStore } from "@/components/ScreenContextProvider";
import { useTheme } from "@/components/ThemeProvider";
import { SCREEN_GUIDES } from "@/lib/chat/screen-guides";
import type { ChatApiResponse, ChatProviderUsed, ScreenContext } from "@/lib/chat/types";

interface MessageEntry {
  id: string;
  role: "user" | "bot";
  text: string;
  meta?: ChatApiResponse;
  isError?: boolean;
}

const EASE_SPRING = { type: "spring" as const, stiffness: 380, damping: 32, mass: 0.9 };
const MAX_CHARS = 500;
const BOT_COLORS = ["#FF8A8A", "#C92A2A"] as const;

function providerLabel(provider: ChatProviderUsed, isTa: boolean): string {
  if (provider === "gemini") return "Gemini";
  if (provider === "groq") return isTa ? "Groq மாற்று" : "Groq fallback";
  if (provider === "policy") return isTa ? "கட்டுப்பாடு" : "Guardrail";
  if (provider === "deterministic_fallback") return isTa ? "நேரடிப் பதிவு" : "Verified record";
  return isTa ? "அமைப்பு" : "System";
}

export function BeaconChat({
  releaseVersion,
  latestMonth,
}: {
  releaseVersion: string;
  latestMonth: string;
}) {
  const pathname = usePathname() || "/";
  const routeKey = deriveRouteKey(pathname);
  const { locale } = useLanguage();
  const isTa = locale === "ta";
  const { theme } = useTheme();
  const { overlay } = useScreenContextStore();

  const [open, setOpen] = useState(false);
  const [infoOpen, setInfoOpen] = useState(false);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<MessageEntry[]>([]);
  const [expandedMetaId, setExpandedMetaId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [srNotice, setSrNotice] = useState("");

  // Expressive Flower AiBotAvatar live state driven by chat lifecycle
  const [botEmotion, setBotEmotion] = useState<AiBotEmotion>("happy");
  const [botActivity, setBotActivity] = useState<AiBotActivity>("idle");
  const [botMotion, setBotMotion] = useState<AiBotMotion | null>(null);
  const [motionKey, setMotionKey] = useState(0);
  const [motionIdx, setMotionIdx] = useState(0);
  const [chuckleKey, setChuckleKey] = useState(0);

  const launcherRef = useRef<HTMLButtonElement | null>(null);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);
  const scrollEndRef = useRef<HTMLDivElement | null>(null);
  const speakTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const moodTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const idleTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const lastReactRef = useRef<number>(0);
  const interactIdxRef = useRef<number>(0);
  const prevPathRef = useRef<string>(pathname);
  const isSleepyRef = useRef<boolean>(false);

  const triggerMotion = useCallback((m: AiBotMotion) => {
    setBotMotion(m);
    setMotionKey((k) => k + 1);
  }, []);

  const cycleMotion = useCallback(() => {
    const next = AI_BOT_MOTIONS[motionIdx % AI_BOT_MOTIONS.length];
    setMotionIdx((i) => i + 1);
    triggerMotion(next);
  }, [motionIdx, triggerMotion]);

  useEffect(() => {
    return () => {
      if (speakTimerRef.current) clearTimeout(speakTimerRef.current);
      if (moodTimerRef.current) clearTimeout(moodTimerRef.current);
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
    };
  }, []);

  // Helper: brief playful emotion + motion reaction, throttled so it stays tasteful
  const reactBriefly = useCallback(
    (emotion: AiBotEmotion, motionName: AiBotMotion, settleMs = 2600, minGapMs = 950) => {
      if (busy) return;
      const now = Date.now();
      if (now - lastReactRef.current < minGapMs) return;
      lastReactRef.current = now;
      isSleepyRef.current = false;
      setBotEmotion(emotion);
      triggerMotion(motionName);
      if (moodTimerRef.current) clearTimeout(moodTimerRef.current);
      moodTimerRef.current = setTimeout(() => {
        setBotEmotion("happy");
      }, settleMs);
    },
    [busy, triggerMotion],
  );

  // React softly when navigating between pages
  useEffect(() => {
    if (prevPathRef.current !== pathname) {
      prevPathRef.current = pathname;
      reactBriefly("happy", "float", 2400, 400);
    }
  }, [pathname, reactBriefly]);

  // Global passive interaction observer: Aqua AI reacts playfully to clicks,
  // filter/slider changes, scroll bursts, and gets sleepy after 25s idle.
  useEffect(() => {
    const CLICK_REACTIONS: Array<[AiBotEmotion, AiBotMotion]> = [
      ["wink", "bounce"],
      ["happy", "jump"],
      ["surprised", "spin"],
      ["love", "wiggle"],
      ["happy", "float"],
    ];

    const resetIdleTimer = () => {
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
      if (isSleepyRef.current && !open && !busy) {
        isSleepyRef.current = false;
        reactBriefly("surprised", "jump", 1800, 300);
      }
      idleTimerRef.current = setTimeout(() => {
        if (!open && !busy) {
          isSleepyRef.current = true;
          setBotEmotion("sleepy");
        }
      }, 25_000);
    };

    const onPointerDown = (e: PointerEvent) => {
      resetIdleTimer();
      const target = e.target as HTMLElement | null;
      if (!target) return;
      // Ignore clicks inside the chat panel or launcher (handled explicitly)
      if (target.closest(".beacon-root")) return;
      if (target.closest("button, a, [role='button'], .leaflet-marker-icon")) {
        const [em, mo] = CLICK_REACTIONS[interactIdxRef.current % CLICK_REACTIONS.length];
        interactIdxRef.current += 1;
        reactBriefly(em, mo, 2200, 1100);
      }
    };

    const onInputChange = (e: Event) => {
      resetIdleTimer();
      const target = e.target as HTMLElement | null;
      if (!target || target.closest(".beacon-root")) return;
      if (target.matches("select, input[type='range'], input[type='checkbox']")) {
        reactBriefly("thinking", "wiggle", 2200, 900);
      }
    };

    const onScroll = () => {
      resetIdleTimer();
    };

    resetIdleTimer();
    window.addEventListener("pointerdown", onPointerDown, { passive: true });
    window.addEventListener("change", onInputChange, { passive: true });
    window.addEventListener("input", onInputChange, { passive: true });
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      if (idleTimerRef.current) clearTimeout(idleTimerRef.current);
      window.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("change", onInputChange);
      window.removeEventListener("input", onInputChange);
      window.removeEventListener("scroll", onScroll);
    };
  }, [busy, open, reactBriefly]);

  const activeEmotion: AiBotEmotion = busy ? "thinking" : botEmotion;
  const activeActivity: AiBotActivity = busy
    ? "idle"
    : botActivity === "speaking"
      ? "speaking"
      : input.trim().length > 0
        ? "listening"
        : "idle";

  const guide = SCREEN_GUIDES[routeKey] ?? SCREEN_GUIDES.other;
  const quickChips = (isTa ? guide.quickChipsTa : guide.quickChipsEn).slice(0, 3);

  const siteSlugFromPath = useMemo(() => {
    const m = /^\/sites\/([^/]+)/.exec(pathname);
    return m ? m[1] : undefined;
  }, [pathname]);

  const screenContext: ScreenContext = useMemo(
    () => ({
      pathname,
      routeKey,
      locale,
      theme,
      siteId: overlay.siteId ?? siteSlugFromPath,
      selectedMonth: overlay.selectedMonth,
      stratumFilter: overlay.stratumFilter,
      categoryFilter: overlay.categoryFilter,
      gradeFilter: overlay.gradeFilter,
      visibleSiteCount: overlay.visibleSiteCount,
      totalSiteCount: overlay.totalSiteCount,
      compareSiteIds: overlay.compareSiteIds,
      interpolatedPreviewOn: overlay.interpolatedPreviewOn,
      scenarioFeatureKey: overlay.scenarioFeatureKey,
      scenarioInputValue: overlay.scenarioInputValue,
    }),
    [pathname, routeKey, locale, theme, overlay, siteSlugFromPath],
  );

  const contextStripText = useMemo(() => {
    const parts: string[] = [pathname === "/" ? "/" : pathname.replace(/\/$/, "") + "/"];
    if (screenContext.selectedMonth) parts.push(screenContext.selectedMonth);
    if (typeof screenContext.visibleSiteCount === "number") {
      parts.push(`${screenContext.visibleSiteCount}/${screenContext.totalSiteCount ?? 24}`);
    }
    if (screenContext.siteId) parts.push(screenContext.siteId.replaceAll("_", " "));
    return parts.join(" · ");
  }, [pathname, screenContext]);

  useEffect(() => {
    if (open) {
      triggerMotion("jump");
      const t = setTimeout(() => inputRef.current?.focus(), 60);
      return () => clearTimeout(t);
    }
    setInfoOpen(false);
  }, [open, triggerMotion]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy, open]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.altKey && (e.key === "c" || e.key === "C")) {
        e.preventDefault();
        setOpen((prev) => !prev);
        return;
      }
      if (e.key === "Escape" && open) {
        e.preventDefault();
        if (infoOpen) {
          setInfoOpen(false);
        } else {
          setOpen(false);
          setTimeout(() => launcherRef.current?.focus(), 30);
        }
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, infoOpen]);

  const scheduleMoodReset = useCallback((speakingMs: number, settleEmotion: AiBotEmotion = "happy") => {
    if (speakTimerRef.current) clearTimeout(speakTimerRef.current);
    if (moodTimerRef.current) clearTimeout(moodTimerRef.current);
    if (speakingMs > 0) {
      setBotActivity("speaking");
      speakTimerRef.current = setTimeout(() => setBotActivity("idle"), speakingMs);
    }
    moodTimerRef.current = setTimeout(() => setBotEmotion(settleEmotion), Math.max(3200, speakingMs + 800));
  }, []);

  const sendQuestion = useCallback(
    async (rawText: string) => {
      const trimmed = rawText.trim();
      if (!trimmed || busy) return;

      const userId = `u-${Date.now()}`;
      setMessages((prev) => [...prev, { id: userId, role: "user", text: trimmed }]);
      setInput("");
      setInfoOpen(false);
      setBusy(true);
      setBotEmotion("thinking");
      setBotActivity("idle");
      setSrNotice(isTa ? "Aqua AI சரிபார்க்கிறது…" : "Aqua AI is checking release records…");

      try {
        const res = await fetch("/api/chat/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question: trimmed,
            locale,
            screen: screenContext,
          }),
        });

        const payload = (await res.json().catch(() => null)) as ChatApiResponse | { error?: string } | null;

        if (!payload || ("error" in payload && !("answer" in payload))) {
          setMessages((prev) => [
            ...prev,
            {
              id: `b-${Date.now()}`,
              role: "bot",
              text:
                (payload && "error" in payload && payload.error) ||
                (isTa
                  ? "சேவையை இப்போது அணுக முடியவில்லை. மீண்டும் முயற்சிக்கவும்."
                  : "Could not reach Aqua AI right now."),
              isError: true,
            },
          ]);
          setBotEmotion("sad");
          triggerMotion("wiggle");
          scheduleMoodReset(0, "neutral");
          return;
        }

        const reply = payload as ChatApiResponse;
        setMessages((prev) => [
          ...prev,
          {
            id: `b-${Date.now()}`,
            role: "bot",
            text: reply.answer,
            meta: reply,
          },
        ]);

        if (reply.status === "refused") {
          setBotEmotion("surprised");
          triggerMotion("wiggle");
          scheduleMoodReset(2200, "neutral");
        } else if (reply.status === "not_found" || reply.status === "rate_limited") {
          setBotEmotion("sad");
          scheduleMoodReset(2200, "neutral");
        } else if (reply.topic === "compare") {
          setBotEmotion("wink");
          triggerMotion("spin");
          scheduleMoodReset(3400, "happy");
        } else {
          setBotEmotion("happy");
          triggerMotion("bounce");
          scheduleMoodReset(3200, "happy");
        }

        setSrNotice(
          isTa
            ? `Aqua AI பதில் தயாராக உள்ளது (${providerLabel(reply.providerUsed, true)})`
            : `Aqua AI replied (${providerLabel(reply.providerUsed, false)})`,
        );
      } catch {
        setMessages((prev) => [
          ...prev,
          {
            id: `b-${Date.now()}`,
            role: "bot",
            text: isTa
              ? "இணைய இணைப்பில் சிக்கல். மீண்டும் முயற்சிக்கவும்."
              : "Network error reaching Aqua AI. Please try again.",
            isError: true,
          },
        ]);
        setBotEmotion("sad");
        triggerMotion("wiggle");
        scheduleMoodReset(0, "neutral");
      } finally {
        setBusy(false);
      }
    },
    [busy, isTa, locale, scheduleMoodReset, screenContext, triggerMotion],
  );

  function handleCopy(id: string, text: string) {
    navigator.clipboard?.writeText(text).then(
      () => {
        setCopiedId(id);
        setBotEmotion("wink");
        setSrNotice(isTa ? "பதில் நகலெடுக்கப்பட்டது" : "Reply copied to clipboard");
        setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1800);
        scheduleMoodReset(0, "happy");
      },
      () => undefined,
    );
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    void sendQuestion(input);
  }

  function handleTextareaKeyDown(e: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      void sendQuestion(input);
    }
  }

  const avatarStyle = { "--bot-face": "#FFFFFF" } as React.CSSProperties;

  return (
    <div className={`beacon-root no-print${open ? " is-open" : ""}`}>
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {srNotice}
      </div>

      <AnimatePresence>
        {open && (
          <motion.div
            key="aqua-ai-backdrop"
            className="beacon-backdrop"
            aria-hidden="true"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.18 }}
            onClick={() => {
              setOpen(false);
              setTimeout(() => launcherRef.current?.focus(), 30);
            }}
          />
        )}
      </AnimatePresence>

      <AnimatePresence>
        {open && (
          <motion.section
            key="aqua-ai-panel"
            className="beacon-panel"
            role="dialog"
            aria-modal="false"
            aria-label={isTa ? "Aqua AI — கடலோர உதவியாளர்" : "Aqua AI assistant"}
            initial={{ opacity: 0, y: 20, scale: 0.94 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 16, scale: 0.95 }}
            transition={EASE_SPRING}
          >
            {/* Clean compact header */}
            <header className="beacon-header">
              <div className="beacon-header-main">
                <button
                  type="button"
                  className="beacon-bot-trigger"
                  onClick={cycleMotion}
                  aria-label={isTa ? "Aqua AI-ஐ அசைத்துப் பார்" : "Animate Aqua AI"}
                >
                  <AiBotAvatar
                    colors={BOT_COLORS}
                    size={36}
                    shape="flower"
                    emotion={activeEmotion}
                    activity={activeActivity}
                    motion={botMotion}
                    motionKey={motionKey}
                    chuckleKey={chuckleKey}
                    followCursor
                    hoverGiggle
                    onTickle={() => setChuckleKey((k) => k + 1)}
                    label="Aqua AI avatar"
                    style={avatarStyle}
                  />
                </button>
                <div style={{ minWidth: 0 }}>
                  <div className="beacon-title-row">
                    <h2 className="beacon-title">Aqua AI</h2>
                    <span className="beacon-scope-pill">
                      {busy
                        ? isTa
                          ? "சிந்திக்கிறது"
                          : "Checking"
                        : activeActivity === "speaking"
                          ? isTa
                            ? "பேசுகிறது"
                            : "Speaking"
                          : activeActivity === "listening"
                            ? isTa
                              ? "கேட்கிறது"
                              : "Listening"
                            : isTa
                              ? "தயார்"
                              : "Ready"}
                    </span>
                  </div>
                </div>
                <div className="beacon-header-actions">
                  <button
                    type="button"
                    className={`beacon-icon-btn${infoOpen ? " is-active" : ""}`}
                    onClick={() => setInfoOpen((v) => !v)}
                    aria-expanded={infoOpen}
                    aria-label={isTa ? "Aqua AI தகவல்" : "About Aqua AI scope"}
                    title={isTa ? "தகவல்" : "Info"}
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <circle cx="12" cy="12" r="9" />
                      <line x1="12" y1="16" x2="12" y2="11" />
                      <line x1="12" y1="8" x2="12.01" y2="8" />
                    </svg>
                  </button>
                  {messages.length > 0 && (
                    <button
                      type="button"
                      className="beacon-icon-btn"
                      onClick={() => {
                        setMessages([]);
                        setExpandedMetaId(null);
                        setBotEmotion("happy");
                        setBotActivity("idle");
                        triggerMotion("float");
                        setSrNotice(isTa ? "உரையாடல் அழிக்கப்பட்டது" : "Chat cleared");
                      }}
                      title={isTa ? "அழி" : "Clear"}
                      aria-label={isTa ? "உரையாடலை அழி" : "Clear chat"}
                    >
                      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <polyline points="3 6 5 6 21 6" />
                        <path d="M19 6l-1 14H6L5 6" />
                      </svg>
                    </button>
                  )}
                  <button
                    type="button"
                    className="beacon-icon-btn"
                    onClick={() => {
                      setOpen(false);
                      setTimeout(() => launcherRef.current?.focus(), 30);
                    }}
                    title={isTa ? "மூடு (Esc)" : "Close (Esc)"}
                    aria-label={isTa ? "Aqua AI-ஐ மூடு" : "Close Aqua AI"}
                  >
                    <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                </div>
              </div>

              <div className="beacon-context-strip">
                <span className="beacon-live-dot" aria-hidden="true" />
                <span className="beacon-context-text" title={contextStripText}>
                  {contextStripText}
                </span>
                <button
                  type="button"
                  className="beacon-explain-btn"
                  onClick={() => void sendQuestion(isTa ? "இந்தப் பக்கத்தை விளக்கு" : "Explain this screen")}
                  disabled={busy}
                >
                  {isTa ? "விளக்கு" : "Explain"}
                </button>
              </div>

              {/* Collapsible info popover behind the header "i" icon */}
              <AnimatePresence initial={false}>
                {infoOpen && (
                  <motion.div
                    className="beacon-info-popover"
                    role="note"
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: "auto", opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    transition={{ duration: 0.2 }}
                  >
                    <p style={{ margin: "0 0 6px" }}>
                      {isTa
                        ? "சரிபார்க்கப்பட்ட AquaTrace AI வெளியீட்டுத் தரவு மற்றும் பக்க வழிகாட்டிகளில் இருந்து மட்டுமே பதிலளிக்கும்."
                        : "Strict scope: verified release data and screen guides only. No web browsing, particle detection claims, or health advice."}
                    </p>
                    <p className="mono" style={{ margin: 0, opacity: 0.85, fontSize: "0.7rem" }}>
                      {releaseVersion} · {latestMonth} · Alt+C
                    </p>
                  </motion.div>
                )}
              </AnimatePresence>
            </header>

            {/* Clean airy body */}
            <div className="beacon-body">
              {messages.length === 0 ? (
                <div className="beacon-welcome-clean">
                  <button
                    type="button"
                    className="beacon-hero-bot-btn"
                    onClick={cycleMotion}
                    aria-label={isTa ? "Aqua AI-ஐத் தட்டி அசைவு பார்" : "Tap Aqua AI to bounce or spin"}
                  >
                    <AiBotAvatar
                      colors={BOT_COLORS}
                      size={92}
                      shape="flower"
                      emotion={activeEmotion}
                      activity={activeActivity}
                      motion={botMotion}
                      motionKey={motionKey}
                      chuckleKey={chuckleKey}
                      followCursor
                      hoverGiggle
                      onTickle={() => setChuckleKey((k) => k + 1)}
                      label="Aqua AI companion"
                      style={avatarStyle}
                    />
                  </button>

                  <p className="beacon-welcome-short">
                    {isTa ? "எப்படி உதவலாம்?" : "How can I help on this page?"}
                  </p>

                  <div className="beacon-chip-grid">
                    {quickChips.map((chip, idx) => (
                      <motion.button
                        key={`${routeKey}-${chip}`}
                        type="button"
                        className="beacon-chip"
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.04 * idx, duration: 0.22 }}
                        whileTap={{ scale: 0.97 }}
                        onClick={() => void sendQuestion(chip)}
                        disabled={busy}
                      >
                        {chip}
                      </motion.button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="beacon-thread">
                  {messages.map((msg) => {
                    const isMetaOpen = expandedMetaId === msg.id;
                    return (
                      <motion.article
                        key={msg.id}
                        className={
                          msg.role === "user"
                            ? "beacon-msg beacon-msg-user"
                            : msg.isError
                              ? "beacon-msg beacon-msg-bot beacon-msg-error"
                              : "beacon-msg beacon-msg-bot"
                        }
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.22 }}
                      >
                        {msg.role === "bot" ? (
                          <FormattedMessage text={msg.text} />
                        ) : (
                          <div className="beacon-msg-text">{msg.text}</div>
                        )}

                        {msg.meta?.compareCards && msg.meta.compareCards.length === 2 && (
                          <div className="beacon-compare-grid">
                            {msg.meta.compareCards.map((c) => (
                              <div key={c.siteId} className="beacon-compare-card">
                                <div className="beacon-compare-name">{c.siteName}</div>
                                <div className="beacon-compare-score tabular">
                                  {c.score !== null ? c.score.toFixed(3) : "—"}
                                </div>
                                <div className="beacon-compare-meta">
                                  {c.date} · Grade {c.evidenceGrade}
                                </div>
                                <div className="beacon-compare-meta tabular">
                                  {c.intervalLow !== null && c.intervalHigh !== null
                                    ? `${c.intervalLow.toFixed(3)}–${c.intervalHigh.toFixed(3)}`
                                    : c.category}
                                </div>
                              </div>
                            ))}
                          </div>
                        )}

                        {msg.meta?.actions && msg.meta.actions.length > 0 && (
                          <div className="beacon-actions">
                            {msg.meta.actions.map((act) => (
                              <Link
                                key={`${act.href}-${act.label}`}
                                href={act.href}
                                className="beacon-action-link"
                                onClick={() => {
                                  if (window.innerWidth < 640) setOpen(false);
                                }}
                              >
                                {act.label}
                                <span aria-hidden="true"> →</span>
                              </Link>
                            ))}
                          </div>
                        )}

                        {msg.role === "bot" && msg.meta && (
                          <div className="beacon-meta-wrap">
                            <div className="beacon-meta-bar">
                              <button
                                type="button"
                                className="beacon-meta-toggle"
                                onClick={() => setExpandedMetaId(isMetaOpen ? null : msg.id)}
                                aria-expanded={isMetaOpen}
                              >
                                <span className={msg.meta.status === "refused" ? "beacon-badge-refuse" : "beacon-badge-ok"}>
                                  {msg.meta.status === "refused"
                                    ? isTa
                                      ? "வரம்பு"
                                      : "Policy"
                                    : isTa
                                      ? "சரிபார்க்கப்பட்டது"
                                      : "Verified"}
                                </span>
                                <span>{providerLabel(msg.meta.providerUsed, isTa)}</span>
                                {msg.meta.isStale && (
                                  <span className="beacon-badge-stale">
                                    {isTa ? "காப்பகம்" : "Archive"}
                                  </span>
                                )}
                              </button>
                              <button
                                type="button"
                                className="beacon-copy-btn"
                                onClick={() => handleCopy(msg.id, msg.text)}
                                aria-label={isTa ? "பதிலை நகலெடு" : "Copy reply"}
                              >
                                {copiedId === msg.id ? (isTa ? "நகல் ✓" : "Copied") : isTa ? "நகல்" : "Copy"}
                              </button>
                            </div>
                            <AnimatePresence initial={false}>
                              {isMetaOpen && (
                                <motion.div
                                  className="beacon-meta-detail"
                                  initial={{ height: 0, opacity: 0 }}
                                  animate={{ height: "auto", opacity: 1 }}
                                  exit={{ height: 0, opacity: 0 }}
                                  transition={{ duration: 0.18 }}
                                >
                                  <div>
                                    Release: <span className="mono">{msg.meta.releaseVersion}</span>
                                  </div>
                                  <div>
                                    Composite: <span className="mono">{msg.meta.latestMonth}</span>
                                    {msg.meta.isStale ? ` (${msg.meta.ageDays}d old)` : ""}
                                  </div>
                                  {msg.meta.citations.length > 0 && (
                                    <div>Sources: {msg.meta.citations.join(", ")}</div>
                                  )}
                                </motion.div>
                              )}
                            </AnimatePresence>
                          </div>
                        )}
                      </motion.article>
                    );
                  })}

                  {busy && (
                    <div className="beacon-msg beacon-msg-bot beacon-thinking" role="status">
                      <span className="beacon-dots" aria-hidden="true">
                        <span />
                        <span />
                        <span />
                      </span>
                      <span>{isTa ? "சரிபார்க்கிறது…" : "Checking…"}</span>
                    </div>
                  )}
                  <div ref={scrollEndRef} />
                </div>
              )}
            </div>

            {/* Clean minimal composer */}
            <form className="beacon-composer" onSubmit={handleSubmit}>
              <div className="beacon-input-wrap">
                <label htmlFor="aqua-ai-input" className="sr-only">
                  {isTa ? "Aqua AI-இடம் கேளுங்கள்" : "Ask Aqua AI"}
                </label>
                <textarea
                  ref={inputRef}
                  id="aqua-ai-input"
                  className="beacon-input"
                  rows={1}
                  maxLength={MAX_CHARS}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleTextareaKeyDown}
                  placeholder={isTa ? "கேள்வி கேளுங்கள்…" : "Ask Aqua AI…"}
                  autoComplete="off"
                  data-gramm="false"
                  data-gramm_editor="false"
                  data-enable-grammarly="false"
                  disabled={busy}
                />
                <motion.button
                  type="submit"
                  className="beacon-send-btn"
                  disabled={busy || !input.trim()}
                  whileTap={{ scale: 0.92 }}
                  aria-label={isTa ? "அனுப்பு" : "Send question"}
                >
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <line x1="22" y1="2" x2="11" y2="13" />
                    <polygon points="22 2 15 22 11 13 2 9 22 2" />
                  </svg>
                </motion.button>
              </div>
              {input.length > 380 && (
                <div className="beacon-char-count tabular">
                  {input.length}/{MAX_CHARS}
                </div>
              )}
            </form>
          </motion.section>
        )}
      </AnimatePresence>

      {/* Independent Floating Flower Companion + compact name pill underneath */}
      <motion.button
        ref={launcherRef}
        type="button"
        className="beacon-launcher"
        aria-expanded={open}
        aria-label={open ? (isTa ? "Aqua AI-ஐ மூடு" : "Close Aqua AI") : isTa ? "Aqua AI உதவியாளரைத் திற" : "Open Aqua AI assistant"}
        onClick={() => setOpen((prev) => !prev)}
        whileHover={{ y: -3, scale: 1.04 }}
        whileTap={{ scale: 0.94 }}
        transition={EASE_SPRING}
      >
        <span className="beacon-launcher-avatar" aria-hidden="true">
          <AiBotAvatar
            colors={BOT_COLORS}
            size={66}
            shape="flower"
            emotion={open ? "wink" : activeEmotion}
            activity={activeActivity}
            motion={botMotion}
            motionKey={motionKey}
            chuckleKey={chuckleKey}
            followCursor
            hoverGiggle
            onTickle={() => setChuckleKey((k) => k + 1)}
            label=""
            style={avatarStyle}
          />
        </span>
        <span className="beacon-launcher-tag">
          {open ? (isTa ? "மூடு" : "Close") : "Aqua AI"}
        </span>
      </motion.button>
    </div>
  );
}
