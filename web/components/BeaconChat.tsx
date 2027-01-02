"use client";

import {
  AI_BOT_MOTIONS,
  AI_BOT_SHAPES,
  AiBotAvatar,
  type AiBotActivity,
  type AiBotEmotion,
  type AiBotMotion,
  type AiBotShape,
} from "@aicss/react/ai-bot-avatar";
import { AnimatePresence, motion } from "motion/react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useLanguage } from "@/components/LanguageProvider";
import { deriveRouteKey, useScreenContextStore } from "@/components/ScreenContextProvider";
import { useTheme } from "@/components/ThemeProvider";
import { SCREEN_GUIDES } from "@/lib/chat/screen-guides";
import type { ChatApiResponse, ChatProviderUsed, ScreenContext } from "@/lib/chat/types";

interface MessageEntry {
  id: string;
  role: "user" | "beacon";
  text: string;
  meta?: ChatApiResponse;
  isError?: boolean;
}

const EASE_SPRING = { type: "spring" as const, stiffness: 380, damping: 32, mass: 0.9 };
const MAX_CHARS = 500;
const BEACON_COLORS = ["#FF8A8A", "#C92A2A"] as const;
const SHAPE_STORAGE_KEY = "aquatrace_beacon_shape";

const SHAPE_LABELS: Record<AiBotShape, string> = {
  flower: "Flower",
  pebble: "Pebble",
  squircle: "Squircle",
  blob: "Blob",
  circle: "Circle",
};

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
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<MessageEntry[]>([]);
  const [expandedMetaId, setExpandedMetaId] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [srNotice, setSrNotice] = useState("");

  // Expressive AiBotAvatar live state driven by chat lifecycle
  const [botShape, setBotShape] = useState<AiBotShape>("flower");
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
    const saved = window.localStorage.getItem(SHAPE_STORAGE_KEY) as AiBotShape | null;
    if (saved && AI_BOT_SHAPES.includes(saved)) {
      setBotShape(saved);
    }
  }, []);

  useEffect(() => {
    return () => {
      if (speakTimerRef.current) clearTimeout(speakTimerRef.current);
      if (moodTimerRef.current) clearTimeout(moodTimerRef.current);
    };
  }, []);

  function selectShape(next: AiBotShape) {
    setBotShape(next);
    window.localStorage.setItem(SHAPE_STORAGE_KEY, next);
    triggerMotion("bounce");
  }

  // Derive live emotion & activity harmoniously from busy / typing / last message
  const activeEmotion: AiBotEmotion = busy ? "thinking" : botEmotion;
  const activeActivity: AiBotActivity = busy
    ? "idle"
    : botActivity === "speaking"
      ? "speaking"
      : input.trim().length > 0
        ? "listening"
        : "idle";

  const guide = SCREEN_GUIDES[routeKey] ?? SCREEN_GUIDES.other;
  const quickChips = isTa ? guide.quickChipsTa : guide.quickChipsEn;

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
      parts.push(`${screenContext.visibleSiteCount}/${screenContext.totalSiteCount ?? 24} sites`);
    }
    if (screenContext.siteId) parts.push(screenContext.siteId.replaceAll("_", " "));
    if (screenContext.stratumFilter && screenContext.stratumFilter !== "all") {
      parts.push(screenContext.stratumFilter.replaceAll("_", " "));
    }
    return parts.join(" · ");
  }, [pathname, screenContext]);

  useEffect(() => {
    if (open) {
      triggerMotion("jump");
      const t = setTimeout(() => inputRef.current?.focus(), 60);
      return () => clearTimeout(t);
    }
  }, [open, triggerMotion]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy, open]);

  // Global keyboard shortcuts: Alt+C toggles Beacon, Escape closes it cleanly.
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.altKey && (e.key === "c" || e.key === "C")) {
        e.preventDefault();
        setOpen((prev) => !prev);
        return;
      }
      if (e.key === "Escape" && open) {
        e.preventDefault();
        setOpen(false);
        setTimeout(() => launcherRef.current?.focus(), 30);
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);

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
      setBusy(true);
      setBotEmotion("thinking");
      setBotActivity("idle");
      setSrNotice(isTa ? "Beacon வெளியீட்டுத் தரவைச் சரிபார்க்கிறது…" : "Beacon is checking release records…");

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
              role: "beacon",
              text:
                (payload && "error" in payload && payload.error) ||
                (isTa
                  ? "சரிபார்ப்புச் சேவையை இப்போது அணுக முடியவில்லை. மீண்டும் முயற்சிக்கவும்."
                  : "Could not reach Beacon right now. The Coastal risk map continues to work normally."),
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
            role: "beacon",
            text: reply.answer,
            meta: reply,
          },
        ]);

        // Match avatar emotion & motion honestly to reply outcome!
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
            ? `Beacon பதில் தயாராக உள்ளது (${providerLabel(reply.providerUsed, true)})`
            : `Beacon replied (${providerLabel(reply.providerUsed, false)})`,
        );
      } catch {
        setMessages((prev) => [
          ...prev,
          {
            id: `b-${Date.now()}`,
            role: "beacon",
            text: isTa
              ? "இணைய இணைப்பு அல்லது சேவையகத் தொடர்பில் சிக்கல். தயவுசெய்து மீண்டும் முயற்சிக்கவும்."
              : "Network error reaching /api/chat/. Please try again when connected.",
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
    <div className="beacon-root no-print">
      <div className="sr-only" aria-live="polite" aria-atomic="true">
        {srNotice}
      </div>

      <AnimatePresence>
        {open && (
          <motion.section
            key="beacon-panel"
            className="beacon-panel"
            role="dialog"
            aria-modal="false"
            aria-label={isTa ? "Beacon — AquaTrace AI வழிகாட்டி" : "Beacon — AquaTrace AI coastal guide"}
            initial={{ opacity: 0, y: 20, scale: 0.94 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 16, scale: 0.95 }}
            transition={EASE_SPRING}
          >
            {/* Header with Onyx → Grapefruit halftone accent + live AiBotAvatar */}
            <header className="beacon-header">
              <div className="beacon-header-main">
                <button
                  type="button"
                  className="beacon-bot-trigger"
                  onClick={cycleMotion}
                  title={isTa ? "Beacon-ஐ அசைத்துப் பார்" : "Tap Beacon to play a motion"}
                  aria-label={isTa ? "Beacon-ஐ அசைத்துப் பார்" : "Play Beacon motion"}
                >
                  <AiBotAvatar
                    colors={BEACON_COLORS}
                    size={38}
                    shape={botShape}
                    emotion={activeEmotion}
                    activity={activeActivity}
                    motion={botMotion}
                    motionKey={motionKey}
                    chuckleKey={chuckleKey}
                    followCursor
                    hoverGiggle
                    onTickle={() => setChuckleKey((k) => k + 1)}
                    label="Beacon animated assistant"
                    style={avatarStyle}
                  />
                </button>
                <div style={{ minWidth: 0 }}>
                  <div className="beacon-title-row">
                    <h2 className="beacon-title">Beacon</h2>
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
                              ? "தரவு மட்டும்"
                              : "Grounded"}
                    </span>
                  </div>
                  <p className="beacon-subtitle">
                    {isTa
                      ? `வெளியீடு ${releaseVersion} · ${latestMonth}`
                      : `Release ${releaseVersion} · ${latestMonth}`}
                  </p>
                </div>
                <div className="beacon-header-actions">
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
                      title={isTa ? "உரையாடலை அழி" : "Clear chat"}
                      aria-label={isTa ? "உரையாடலை அழி" : "Clear chat"}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                        <polyline points="3 6 5 6 21 6" />
                        <path d="M19 6l-1 14H6L5 6" />
                        <path d="M10 11v6" />
                        <path d="M14 11v6" />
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
                    aria-label={isTa ? "Beacon-ஐ மூடு" : "Close Beacon"}
                  >
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                </div>
              </div>

              <div className="beacon-context-strip">
                <span className="beacon-live-dot" aria-hidden="true" />
                <span className="beacon-context-text" title={contextStripText}>
                  {isTa ? "படிக்கும் திரை: " : "Reading: "}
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
            </header>

            {/* Body */}
            <div className="beacon-body">
              {messages.length === 0 ? (
                <div className="beacon-welcome">
                  {/* Centerpiece expressive AiBotAvatar */}
                  <div className="beacon-welcome-hero">
                    <button
                      type="button"
                      className="beacon-hero-bot-btn"
                      onClick={cycleMotion}
                      aria-label={isTa ? "Beacon-ஐத் தட்டி அசைவு பார்" : "Tap Beacon to bounce or spin"}
                    >
                      <AiBotAvatar
                        colors={BEACON_COLORS}
                        size={82}
                        shape={botShape}
                        emotion={activeEmotion}
                        activity={activeActivity}
                        motion={botMotion}
                        motionKey={motionKey}
                        chuckleKey={chuckleKey}
                        followCursor
                        hoverGiggle
                        onTickle={() => setChuckleKey((k) => k + 1)}
                        label="Beacon coastal companion"
                        style={avatarStyle}
                      />
                    </button>
                    <div className="beacon-shape-row" role="group" aria-label={isTa ? "Beacon வடிவம்" : "Beacon avatar shape"}>
                      {AI_BOT_SHAPES.map((shape) => (
                        <button
                          key={shape}
                          type="button"
                          className={`beacon-shape-pill${botShape === shape ? " is-active" : ""}`}
                          onClick={() => selectShape(shape)}
                          aria-pressed={botShape === shape}
                        >
                          {SHAPE_LABELS[shape]}
                        </button>
                      ))}
                    </div>
                  </div>

                  <p className="beacon-welcome-lead">
                    {isTa
                      ? "வணக்கம்! இந்தப் பக்கத்தைப் புரிந்துகொள்ளவும், 24 கடலோர தளங்களின் சரிபார்க்கப்பட்ட தரவைப் பார்க்கவும் உதவுவேன்."
                      : "Ask about the screen you are viewing, compare any of the 24 coastal sites, or check grades, intervals, and methods."}
                  </p>
                  <div className="beacon-guard-box">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                    </svg>
                    <span>
                      {isTa
                        ? "இணையத் தேடல் இல்லை. AquaTrace AI-இன் சரிபார்க்கப்பட்ட தரவிலிருந்து மட்டுமே பதில்."
                        : "Strict scope: verified release data and screen guides only. No web browsing or health advice."}
                    </span>
                  </div>

                  <div className="beacon-chips-label">
                    {isTa ? "இந்தப் பக்கத்திற்கான கேள்விகள்" : "Suggested for this screen"}
                  </div>
                  <div className="beacon-chip-grid">
                    {quickChips.map((chip, idx) => (
                      <motion.button
                        key={`${routeKey}-${chip}`}
                        type="button"
                        className="beacon-chip"
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: 0.04 * idx, duration: 0.24 }}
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
                        <div className="beacon-msg-text">{msg.text}</div>

                        {/* Optional verified two-site compare card */}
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

                        {/* Inline safe deep-link actions */}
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

                        {/* Provenance & verification bar */}
                        {msg.role === "beacon" && msg.meta && (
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
                      <span>{isTa ? "வெளியீட்டுத் தரவைச் சரிபார்க்கிறது…" : "Checking release records…"}</span>
                    </div>
                  )}
                  <div ref={scrollEndRef} />
                </div>
              )}
            </div>

            {/* Footer composer */}
            <form className="beacon-composer" onSubmit={handleSubmit}>
              <div className="beacon-input-wrap">
                <label htmlFor="beacon-question-input" className="sr-only">
                  {isTa ? "Beacon-இடம் கேள்வி கேளுங்கள்" : "Ask Beacon about this screen or verified release data"}
                </label>
                <textarea
                  ref={inputRef}
                  id="beacon-question-input"
                  className="beacon-input"
                  rows={1}
                  maxLength={MAX_CHARS}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleTextareaKeyDown}
                  placeholder={
                    isTa
                      ? "இந்தப் பக்கம் அல்லது 24 தளங்களைப் பற்றிக் கேளுங்கள்…"
                      : "Ask about this screen or any of the 24 sites…"
                  }
                  disabled={busy}
                />
                <motion.button
                  type="submit"
                  className="beacon-send-btn"
                  disabled={busy || !input.trim()}
                  whileTap={{ scale: 0.92 }}
                  aria-label={isTa ? "கேள்வி அனுப்பு" : "Send question"}
                >
                  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <line x1="22" y1="2" x2="11" y2="13" />
                    <polygon points="22 2 15 22 11 13 2 9 22 2" />
                  </svg>
                </motion.button>
              </div>
              <div className="beacon-footnote">
                <span>
                  {isTa
                    ? "திட்டத் தரவு மட்டும் · Alt+C"
                    : "Verified release only · Zero web browsing · Alt+C"}
                </span>
                {input.length > 350 && (
                  <span className="tabular">
                    {input.length}/{MAX_CHARS}
                  </span>
                )}
              </div>
            </form>
          </motion.section>
        )}
      </AnimatePresence>

      {/* Floating Launcher Pill with live cursor-tracking AiBotAvatar */}
      <motion.button
        ref={launcherRef}
        type="button"
        className="beacon-launcher"
        aria-expanded={open}
        aria-label={open ? (isTa ? "Beacon-ஐ மூடு" : "Close Beacon assistant") : isTa ? "Beacon உதவியாளரைத் திற (Alt+C)" : "Open Beacon assistant (Alt+C)"}
        onClick={() => setOpen((prev) => !prev)}
        whileHover={{ y: -2, scale: 1.03 }}
        whileTap={{ scale: 0.95 }}
        transition={EASE_SPRING}
      >
        <span className="beacon-launcher-avatar" aria-hidden="true">
          <AiBotAvatar
            colors={BEACON_COLORS}
            size={36}
            shape={botShape}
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
        <span className="beacon-launcher-label">{open ? (isTa ? "மூடு" : "Close") : "Beacon"}</span>
      </motion.button>
    </div>
  );
}
