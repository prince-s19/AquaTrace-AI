import type { RetrievalContext } from "./retriever";

const NUMBER_TOKEN_RE = /(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)(?![A-Za-z0-9_])/g;
const DOI_RE = /\b10\.\d{4,9}\/[-._;()/:A-Za-z0-9]+\b/g;
const AUTHOR_YEAR_RE = /\b([A-Z][a-z]+)\s+(?:et al\.?\s+)?\(?((?:19|20)\d{2})\)?(?![-\d])/g;
const STALE_MARKER_RE = /\b(stale|archive|older than|\d+\s+days\s+old|பழைய|காப்பக)\b/i;
const SECRET_LEAK_RE = /\b(AIza[0-9A-Za-z_-]{20,}|gsk_[0-9A-Za-z]{20,}|GEMINI_API_KEY|GROQ_API_KEY|CDSAPI_KEY)\b/;

const VERIFIED_AUTHORS: Record<string, string> = {
  biermann: "2020",
  sebille: "2020",
  nechad: "2010",
  banik: "2024",
};

const BANNED_AUTHOR_YEAR = [
  "kumar 2022",
  "kumar et al. 2022",
  "kumar et al. (2022)",
  "xu 2021",
  "xu et al. 2021",
  "xu et al. (2021)",
  "ravi 2018",
  "ravi et al. 2018",
  "ravi et al. (2018)",
];

const FORBIDDEN_PHRASES = [
  "live map",
  "detects microplastic particles",
  "microplastic particle detected",
  "safe beach",
  "unsafe beach",
  "safe to swim",
  "unsafe to swim",
  "safe to eat",
  "unsafe to eat",
  "particles per cubic metre",
  "particles/m3",
  "particles/m^3",
];

const HARMLESS_NUMBERS = new Set([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]);
const ALLOWED_NON_AUTHOR_WORDS = new Set([
  "aquatrace",
  "beacon",
  "sentinel",
  "glofas",
  "copernicus",
  "dec",
  "ridge",
  "jan",
  "feb",
  "mar",
  "apr",
  "may",
  "jun",
  "jul",
  "aug",
  "sep",
  "oct",
  "nov",
  "release",
  "archive",
  "data",
  "year",
  "in",
  "since",
  "level",
]);

export interface VerificationResult {
  ok: boolean;
  errors: string[];
}

function matchesAllowedNumber(value: number, allowed: Set<number>): boolean {
  for (const ref of allowed) {
    if (Math.abs(value - ref) <= 1e-6) return true;
  }
  return false;
}

export function verifyAnswer(answer: string, context: RetrievalContext): VerificationResult {
  const text = answer.trim();
  const low = text.toLowerCase();
  const errors: string[] = [];

  if (!text) {
    return { ok: false, errors: ["Empty answer."] };
  }

  // 1. Secret leak guard
  if (SECRET_LEAK_RE.test(text)) {
    errors.push("Answer referenced credential-like text.");
  }

  // 2. Forbidden public wording
  for (const phrase of FORBIDDEN_PHRASES) {
    if (low.includes(phrase)) {
      errors.push(`Forbidden wording '${phrase}' found in answer.`);
    }
  }

  // 3. Unverified / banned citations
  for (const bad of BANNED_AUTHOR_YEAR) {
    if (low.includes(bad)) {
      errors.push(`Unverified banned citation '${bad}' found.`);
    }
  }

  AUTHOR_YEAR_RE.lastIndex = 0;
  let match: RegExpExecArray | null;
  while ((match = AUTHOR_YEAR_RE.exec(text)) !== null) {
    const author = match[1].toLowerCase();
    const year = match[2];
    if (VERIFIED_AUTHORS[author]) {
      if (VERIFIED_AUTHORS[author] !== year) {
        errors.push(`Citation year mismatch: '${match[0]}'.`);
      }
    } else if (!ALLOWED_NON_AUTHOR_WORDS.has(author)) {
      errors.push(`Unverified citation '${match[0]}' not in Appendix C.`);
    }
  }

  DOI_RE.lastIndex = 0;
  while ((match = DOI_RE.exec(text)) !== null) {
    errors.push(`Unverified DOI '${match[0]}' not in retrieved allow-list.`);
  }

  // 4. Strict numeric grounding check
  NUMBER_TOKEN_RE.lastIndex = 0;
  while ((match = NUMBER_TOKEN_RE.exec(text)) !== null) {
    const rawNum = match[1];
    const val = Number(rawNum);
    if (!Number.isFinite(val) || HARMLESS_NUMBERS.has(val)) continue;
    if (!matchesAllowedNumber(val, context.allowedNumbers)) {
      errors.push(`Number '${rawNum}' does not match any verified release figure.`);
    }
  }

  // 5. Stale-data-first ordering check when reporting decimal score figures
  if (context.isStale) {
    const firstDecimal = /\b0\.\d+\b/.exec(text);
    if (firstDecimal) {
      const marker = STALE_MARKER_RE.exec(text);
      if (!marker || marker.index > firstDecimal.index) {
        errors.push("Stale/archive notice must appear before any score figure.");
      }
    }
  }

  return { ok: errors.length === 0, errors };
}
