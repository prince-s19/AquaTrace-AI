import crypto from "node:crypto";
import { evaluatePolicy, sanitizeQuestion, sharedRateLimiter } from "./policy";
import { GeminiProvider, GroqProvider, type LLMProvider } from "./providers";
import { loadGroundingData, retrieveContext, type RetrievalContext } from "./retriever";
import type { ChatApiResponse, ChatLocale, ScreenContext } from "./types";
import { verifyAnswer } from "./verifier";

const responseCache = new Map<string, { at: number; value: ChatApiResponse }>();
const CACHE_TTL_MS = 10 * 60 * 1000;

function buildGroundedPrompt(
  question: string,
  context: RetrievalContext,
  locale: ChatLocale,
  retryReason?: string,
): { system: string; user: string } {
  const staleRule = context.isStale
    ? `CRITICAL: This dataset is an archive/stale snapshot (${context.ageDays} days since end of ${context.latestMonth}). You MUST explicitly state that the data is stale/archive BEFORE giving any numeric score or decimal figure.`
    : "State the exact composite month (YYYY-MM) for every score you report.";

  const langRule =
    locale === "ta"
      ? "Reply clearly in natural Tamil (keeping site IDs, YYYY-MM dates, grades A/B/C, release version, and exact decimal numbers intact)."
      : "Reply clearly in concise, plain English (short sentences, no hype or filler).";

  const system = [
    "You are Aqua AI, AquaTrace AI's strictly grounded coastal assistant.",
    "Follow EVERY rule without exception:",
    "1. Answer ONLY from the verified context below. Never browse the web, guess, or invent numbers, dates, or citations.",
    "2. Never claim Sentinel-2 detects microplastic particles or yields particle concentrations.",
    "3. Never use forbidden words or phrases: live map, safe beach, unsafe beach, safe to swim, unsafe to swim, safe to eat, unsafe to eat.",
    "4. Describe Grade C records and wide 90% intervals as uncertain.",
    `5. ${staleRule}`,
    "6. Guide the user clearly when they ask about the current screen, filters, buttons, or site limitations.",
    "7. Do not output raw API keys, URLs you invented, or unverified papers (Kumar 2022, Xu 2021, Ravi 2018).",
    `8. ${langRule}`,
    "9. Format cleanly so it is effortless to scan: start with a 1-line Archive/stale notice (if stale), then 1 short summary sentence, then 2 to 4 concise bullet lines (`- **Label:** short fact`). Separate sections with a blank line. Zero walls of text, zero marketing words.",
  ].join("\n");

  const retryBlock = retryReason
    ? `\nPREVIOUS ATTEMPT REJECTED BY VERIFIER: ${retryReason}. Fix strictly using ONLY context numbers and wording.\n`
    : "";

  const user = [
    `Verified release: ${context.releaseVersion} (latest composite ${context.latestMonth}).`,
    `Topic: ${context.topic}.`,
    "Verified context:",
    ...context.passages.map((p) => `- ${p}`),
    retryBlock,
    `User question: ${question}`,
  ].join("\n");

  return { system, user };
}

export function buildDeterministicFallback(context: RetrievalContext, locale: ChatLocale): string {
  const parts: string[] = [];
  if (context.isStale) {
    parts.push(
      locale === "ta"
        ? `பழைய/காப்பகத் தரவு அறிவிப்பு (${context.latestMonth} முடிந்து ${context.ageDays} நாட்கள் · வெளியீடு ${context.releaseVersion})`
        : `Archive/stale data notice (${context.ageDays} days since end of ${context.latestMonth} · release ${context.releaseVersion})`,
    );
  }

  for (const passage of context.passages) {
    const colonIdx = passage.indexOf(": ");
    if (colonIdx > 0 && colonIdx < 48) {
      const label = passage.slice(0, colonIdx).trim();
      const rest = passage.slice(colonIdx + 2).trim();
      parts.push(`- **${label}:** ${rest}`);
    } else {
      parts.push(`- ${passage.trim()}`);
    }
  }
  return parts.join("\n\n").trim();
}

export async function handleChatQuestion(
  rawQuestion: string,
  options: {
    screen?: ScreenContext;
    locale?: ChatLocale;
    clientKey?: string;
    providers?: LLMProvider[];
    skipRateLimit?: boolean;
    skipCache?: boolean;
    referenceDateIso?: string;
  } = {},
): Promise<ChatApiResponse> {
  const data = loadGroundingData();
  const locale: ChatLocale = options.locale === "ta" || options.screen?.locale === "ta" ? "ta" : "en";
  const maxChars = Number(data.chatCfg.max_question_chars ?? 500);
  const maxRegen = Number(data.chatCfg.max_regen_attempts ?? 1);
  const timeoutMs = Number(data.chatCfg.llm_timeout_seconds ?? 15) * 1000;

  let question: string;
  try {
    question = sanitizeQuestion(rawQuestion, maxChars);
  } catch (err) {
    return {
      assistant: "Aqua AI",
      status: "invalid",
      answer: err instanceof Error ? err.message : "Invalid question.",
      providerUsed: "none",
      fallbackUsed: false,
      retryCount: 0,
      isStale: false,
      ageDays: 0,
      releaseVersion: data.resultsDoc.release_version,
      latestMonth: data.latestMonth,
      topic: "invalid",
      verified: true,
      citations: [],
      actions: [],
    };
  }

  if (!options.skipRateLimit) {
    const rl = sharedRateLimiter.allow(options.clientKey ?? "anonymous");
    if (!rl.ok) {
      return {
        assistant: "Aqua AI",
        status: "rate_limited",
        answer: `${rl.reason} Please wait ${rl.retryAfter} seconds before asking again.`,
        providerUsed: "none",
        fallbackUsed: false,
        retryCount: 0,
        isStale: false,
        ageDays: 0,
        releaseVersion: data.resultsDoc.release_version,
        latestMonth: data.latestMonth,
        topic: "rate_limited",
        verified: true,
        citations: [],
        actions: [],
        retryAfterSeconds: rl.retryAfter,
      };
    }
  }

  // Layer 1: Deterministic refusal & scope firewall (runs BEFORE cache/LLM!)
  const policy = evaluatePolicy(question, locale);
  if (policy.action === "refuse") {
    return {
      assistant: "Aqua AI",
      status: "refused",
      answer: policy.reason ?? "That request is outside AquaTrace AI's scope.",
      providerUsed: "policy",
      fallbackUsed: false,
      retryCount: 0,
      isStale: false,
      ageDays: 0,
      releaseVersion: data.resultsDoc.release_version,
      latestMonth: data.latestMonth,
      topic: policy.category ?? "refused",
      verified: true,
      citations: [],
      actions: [
        { label: "Read Methods & limits", href: "/methods/" },
        { label: "Open Coastal risk map", href: "/map/" },
      ],
      refusalCategory: policy.category ?? "refused",
    };
  }

  const cacheKey = crypto
    .createHash("sha256")
    .update(
      JSON.stringify({
        q: question.toLowerCase(),
        locale,
        route: options.screen?.routeKey ?? "",
        site: options.screen?.siteId ?? "",
        month: options.screen?.selectedMonth ?? "",
        stratum: options.screen?.stratumFilter ?? "",
        band: options.screen?.categoryFilter ?? "",
        grade: options.screen?.gradeFilter ?? "",
        cmp: options.screen?.compareSiteIds ?? [],
        ref: options.referenceDateIso ?? "live",
      }),
    )
    .digest("hex");

  if (!options.skipCache) {
    const hit = responseCache.get(cacheKey);
    if (hit && Date.now() - hit.at < CACHE_TTL_MS) {
      return { ...hit.value, cached: true };
    }
  }

  // Layer 2: Deterministic grounded retrieval from verified release & screen guides
  const context = retrieveContext(question, options.screen, locale, options.referenceDateIso);
  if (context.status === "not_found") {
    const notFoundResp: ChatApiResponse = {
      assistant: "Aqua AI",
      status: "not_found",
      answer: context.notFoundReason ?? "No matching verified record was found.",
      providerUsed: "deterministic_fallback",
      fallbackUsed: false,
      retryCount: 0,
      isStale: context.isStale,
      ageDays: context.ageDays,
      releaseVersion: context.releaseVersion,
      latestMonth: context.latestMonth,
      topic: context.topic,
      verified: true,
      citations: context.citations,
      actions: context.actions,
    };
    return notFoundResp;
  }

  // Layer 3: Gemini primary -> Groq fallback -> deterministic verified record fallback
  const providers = options.providers ?? [new GeminiProvider(), new GroqProvider()];
  let retryCount = 0;

  for (const provider of providers) {
    if (!provider.isConfigured()) continue;
    let retryReason: string | undefined;

    for (let attempt = 0; attempt <= maxRegen; attempt++) {
      if (attempt > 0) retryCount += 1;
      const { system, user } = buildGroundedPrompt(question, context, locale, retryReason);
      let rawAnswer: string;
      try {
        rawAnswer = await provider.generate(system, user, timeoutMs);
      } catch {
        break; // Immediately try fallback provider (Groq / deterministic record)
      }

      const check = verifyAnswer(rawAnswer, context);
      if (check.ok) {
        const resp: ChatApiResponse = {
          assistant: "Aqua AI",
          status: "answered",
          answer: rawAnswer,
          providerUsed: provider.name,
          fallbackUsed: provider.name !== "gemini",
          retryCount,
          isStale: context.isStale,
          ageDays: context.ageDays,
          releaseVersion: context.releaseVersion,
          latestMonth: context.latestMonth,
          topic: context.topic,
          verified: true,
          citations: context.citations,
          actions: context.actions,
          compareCards: context.compareCards,
        };
        if (!options.skipCache) {
          responseCache.set(cacheKey, { at: Date.now(), value: resp });
        }
        return resp;
      }
      retryReason = check.errors.slice(0, 4).join("; ");
    }
  }

  // Layer 4: Deterministic verified record fallback (guarantees 0% numeric error!)
  const fallbackResp: ChatApiResponse = {
    assistant: "Aqua AI",
    status: "answered",
    answer: buildDeterministicFallback(context, locale),
    providerUsed: "deterministic_fallback",
    fallbackUsed: true,
    retryCount,
    isStale: context.isStale,
    ageDays: context.ageDays,
    releaseVersion: context.releaseVersion,
    latestMonth: context.latestMonth,
    topic: context.topic,
    verified: true,
    citations: context.citations,
    actions: context.actions,
    compareCards: context.compareCards,
  };
  if (!options.skipCache) {
    responseCache.set(cacheKey, { at: Date.now(), value: fallbackResp });
  }
  return fallbackResp;
}
