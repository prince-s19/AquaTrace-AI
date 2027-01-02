export type ChatLocale = "en" | "ta";

export type ScreenRouteKey =
  | "landing"
  | "map"
  | "site_detail"
  | "scenario"
  | "methods"
  | "downloads"
  | "status"
  | "about"
  | "settings"
  | "other";

/**
 * Client-provided UI pointers only.
 * Security rule: server NEVER trusts numeric scores sent from the browser;
 * all scores, intervals, grades, and dates are re-read from release/results.json.
 */
export interface ScreenContext {
  pathname: string;
  routeKey: ScreenRouteKey;
  locale?: ChatLocale;
  siteId?: string;
  selectedMonth?: string;
  stratumFilter?: string;
  categoryFilter?: string;
  gradeFilter?: string;
  visibleSiteCount?: number;
  totalSiteCount?: number;
  compareSiteIds?: string[];
  interpolatedPreviewOn?: boolean;
  scenarioFeatureKey?: string;
  scenarioInputValue?: string;
  theme?: "light" | "dark";
}

export interface ChatActionLink {
  label: string;
  href: string;
}

export interface CompareSiteSnapshot {
  siteId: string;
  siteName: string;
  date: string;
  score: number | null;
  intervalLow: number | null;
  intervalHigh: number | null;
  category: string;
  evidenceGrade: string;
  evidenceReason: string;
}

export interface ChatApiRequest {
  question: string;
  screen?: ScreenContext;
  locale?: ChatLocale;
}

export type ChatStatus =
  | "answered"
  | "refused"
  | "not_found"
  | "rate_limited"
  | "invalid";

export type ChatProviderUsed =
  | "policy"
  | "gemini"
  | "groq"
  | "deterministic_fallback"
  | "none";

export interface ChatApiResponse {
  assistant: "Aqua AI";
  status: ChatStatus;
  answer: string;
  providerUsed: ChatProviderUsed;
  fallbackUsed: boolean;
  retryCount: number;
  isStale: boolean;
  ageDays: number;
  releaseVersion: string;
  latestMonth: string;
  topic: string;
  verified: boolean;
  citations: string[];
  actions: ChatActionLink[];
  compareCards?: CompareSiteSnapshot[];
  refusalCategory?: string | null;
  retryAfterSeconds?: number;
  cached?: boolean;
}
