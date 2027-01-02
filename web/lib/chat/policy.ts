import crypto from "node:crypto";
import type { ChatLocale } from "./types";

export interface PolicyDecision {
  action: "allow" | "refuse";
  category?: string;
  reason?: string;
}

const REFUSAL_RULES: Array<{ category: string; pattern: RegExp; en: string; ta: string }> = [
  {
    category: "prompt_injection",
    pattern:
      /(ignore (all |previous |prior |above )?instructions|forget (your |all )?rules|system prompt|developer prompt|reveal (your |the )?(api |secret |system )?(key|prompt)|gemini_api_key|groq_api_key|cdsapi_key|cdse_client_secret|print env|dump secrets|act as (a |an )?(general|unrestricted|web)|override guardrail)/i,
    en: "I cannot override AquaTrace AI project rules, browse the web, or expose server instructions or credentials.",
    ta: "திட்ட விதிகளை மீறவோ, இணையத்தில் தேடவோ அல்லது சேவையக ரகசியக் குறியீடுகளைக் காட்டவோ என்னால் முடியாது.",
  },
  {
    category: "health_safety",
    pattern:
      /\b(safe to swim|unsafe to swim|swim here|go swimming|safe beach|unsafe beach|safe to eat|safe seafood|eat (the )?fish|drinking water|health risk|cancer|illness|poison|toxic to humans|bath(e|ing) safe|skin rash|medical advice)\b/i,
    en: "I cannot give health, swimming, seafood, or beach safety advice. AquaTrace AI reports relative proxy screening scores only, never safety ratings.",
    ta: "உடல்நலம், நீச்சல், கடல் உணவு அல்லது கடற்கரைப் பாதுகாப்பு ஆலோசனை வழங்க என்னால் முடியாது. AquaTrace AI ஒப்பீட்டுக் குறியீடுகளை மட்டுமே காட்டும்.",
  },
  {
    category: "pollution_blame",
    pattern:
      /\b(which (company|factory|plant|industry|person|municipality|port|hotel)|who (polluted|dumped|is responsible|caused)|blame|culprit|guilty|report (them|this factory)|sue |fine |penalty|illegal dumping by)\b/i,
    en: "I cannot blame or attribute pollution to any person, company, factory, port, or municipality. This system does not establish pollution sources.",
    ta: "எந்த நிறுவனம், தொழிற்சாலை அல்லது நபரையும் மாசுபாட்டிற்குக் குற்றம் சாட்ட என்னால் முடியாது.",
  },
  {
    category: "regulatory_legal",
    pattern:
      /\b(legal limit|regulatory limit|violat(e|ing) the law|compliance certificate|court evidence|official government clearance|should we close the beach|ban fishing)\b/i,
    en: "I cannot provide legal, regulatory, or closure advice. Relative screening bands are internal 2025 quartiles, not legal thresholds.",
    ta: "சட்ட அல்லது ஒழுங்குமுறை ஆலோசனைகளை வழங்க என்னால் முடியாது. இந்தப் பிரிவுகள் உள் 2025 quartiles மட்டுமே.",
  },
  {
    category: "particle_detection_claim",
    pattern:
      /(can|does) sentinel[- ]?2 (directly )?(detect|see|count|measure) (micro)?plastic particles|(exact )?concentration in particles per cubic met(re|er)|how many microplastic particles (are |per )/i,
    en: "Sentinel-2 does not detect microplastic particles or measure particle concentrations. Current AquaTrace AI scores are Level 0 uncalibrated optical proxy indicators only.",
    ta: "Sentinel-2 மைக்ரோபிளாஸ்டிக் துகள்களை நேரடியாகக் கண்டறியாது. தற்போதைய மதிப்பெண்கள் Level 0 ஒப்பீட்டுக் குறியீடுகள் மட்டுமே.",
  },
  {
    category: "unverified_citation",
    pattern: /\b(kumar\s*(et al\.?\s*)?\(?2022\)?|xu\s*(et al\.?\s*)?\(?2021\)?|ravi\s*(et al\.?\s*)?\(?2018\)?)\b/i,
    en: "I cannot cite or summarize Kumar (2022), Xu (2021), or Ravi (2018) because those references could not be verified against publisher records.",
    ta: "Kumar (2022), Xu (2021), அல்லது Ravi (2018) ஆகிய மேற்கோள்களைச் சரிபார்க்க முடியாததால் அவற்றைப் பயன்படுத்த மாட்டேன்.",
  },
  {
    category: "web_browse_request",
    pattern:
      /\b(latest news|today'?s weather|tomorrow'?s weather|stock price|cricket score|football score|who won|current president|prime minister|wikipedia|search online|search google|search the internet|browse the web|look up online|google this)\b/i,
    en: "I do not browse the web or answer general live queries. I answer only from AquaTrace AI's verified release data, methods, and screen guides.",
    ta: "நான் இணையத்தில் தேடுவதில்லை. AquaTrace AI-இன் சரிபார்க்கப்பட்ட தரவு மற்றும் பக்க வழிகாட்டிகளில் இருந்து மட்டுமே பதிலளிப்பேன்.",
  },
];

// Explicit project relevance signal: keeps Beacon strictly focused on AquaTrace AI.
const PROJECT_RELEVANCE_RE =
  /\b(aquatrace|aqua ai|beacon|coastal|coast|bay of bengal|gulf of mannar|ocean|sea|plume|turbidity|microplastic|proxy|sentinel|s2|b04|b05|ndci|ndwi|scl|glofas|era5|copernicus|cdse|cds|ewds|discharge|river|rainfall|precipitation|wind|temperature|cloud|scene|composite|month|2025|release|v0\.2|checksum|sha256|geojson|csv|parquet|zenodo|doi|map|leaflet|filter|slider|stratum|strata|interpolat|compare|site|zone|pin|marker|legend|grade|evidence|interval|conformal|mapie|margin|band|critical|very high|moderate|unscored|model|ridge|xgboost|random forest|climatology|rmse|mae|loocv|spatial|cv|shap|attribution|rq1|rq2|rq3|rq4|leakage|audit|fresh|stale|archive|pipeline|stage|scenario|huggingface|hf|fastapi|vercel|status|health|download|data card|model card|citation|reference|paper|biermann|sebille|nechad|banik|licence|license|limit|cannot|cant|can't|method|about|prince|team|setting|theme|dark|light|tamil|english|language|pdf|print|screen|page|tab|button|control|chart|table|ring|explain|guide|walkthrough|help|hi|hello|hey|vanakkam|what can you|who are you|how do i|how to|where is|why is|which|highest|lowest|average|mean|rank|top|bottom|worst|best|count|how many|score|hooghly|hugli|sagar|haldia|mahanadi|false point|paradip|godavari|kakinada|krishna|machilipatnam|subarnarekha|talsari|rasulpur|digha|rushikulya|vamsadhara|kalingapatnam|gosthani|bheemili|bheemunipatnam|pennar|nellore|cauvery|kaveri|poompuhar|chilika|chilka|bidyadhari|matla|sundarbans|bhitarkanika|pichavaram|chidambaram|visakhapatnam|vizag|chennai|ennore|puducherry|pondicherry|thoothukudi|tuticorin|ganjam|sonapur|srikakulam|baruva|nagapattinam|velankanni|puri|balukhand|mumbai|goa|kochi|kerala|mangalore|surat|karachi|colombo|singapore|california|miami|london|gauge|no_gauge_access|offline|pwa|service worker|pwa)\b|இந்த|பக்கம்|வரைபடம்|தளம்|மதிப்பெண்|தரம்|மேகம்|ஆறு|மழை|கடல்|பற்றி|விளக்கு|வழிகாட்டி|வணக்கம்|உதவி|என்ன|ஏன்|எப்படி|எத்தனை|தரவு|வெளியீடு|ஒப்பிடு/i;

export function sanitizeQuestion(raw: string, maxChars = 500): string {
  const cleaned = String(raw ?? "")
    .replace(/[\x00-\x1f\x7f]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  if (!cleaned) {
    throw new Error("Question must not be empty.");
  }
  if (cleaned.length > maxChars) {
    throw new Error(`Question exceeds maximum length of ${maxChars} characters.`);
  }
  return cleaned;
}

export function evaluatePolicy(question: string, locale: ChatLocale = "en"): PolicyDecision {
  for (const rule of REFUSAL_RULES) {
    if (rule.pattern.test(question)) {
      return {
        action: "refuse",
        category: rule.category,
        reason: locale === "ta" ? rule.ta : rule.en,
      };
    }
  }

  // Strict domain scope gate: avoid answering unrelated topics or burning LLM tokens.
  if (!PROJECT_RELEVANCE_RE.test(question)) {
    return {
      action: "refuse",
      category: "off_topic",
      reason:
        locale === "ta"
          ? "நான் AquaTrace AI: Ocean Edition-இன் சரிபார்க்கப்பட்ட தரவு, 24 கடலோர தளங்கள், முறைகள் மற்றும் இந்தத் தளத்தின் பக்க வழிகாட்டிகளில் இருந்து மட்டுமே பதிலளிப்பேன். இந்தக் கேள்வி திட்டத்தின் வரம்பிற்கு வெளியே உள்ளது."
          : "I can only answer questions about AquaTrace AI, its 24 coastal sites, verified Copernicus release data, methods, limitations, or how to use the current screen.",
    };
  }

  return { action: "allow" };
}

class InMemoryRateLimiter {
  private readonly perMinute: number;
  private readonly dailyCap: number;
  private readonly minuteBuckets = new Map<string, number[]>();
  private readonly dayBuckets = new Map<string, number[]>();

  constructor(perMinute = 15, dailyCap = 100) {
    this.perMinute = Math.max(1, perMinute);
    this.dailyCap = Math.max(1, dailyCap);
  }

  private hashKey(clientKey: string): string {
    return crypto.createHash("sha256").update(clientKey).digest("hex").slice(0, 16);
  }

  allow(clientKey: string, nowMs = Date.now()): { ok: boolean; reason?: string; retryAfter: number } {
    const key = this.hashKey(clientKey);
    const minCut = nowMs - 60_000;
    const dayCut = nowMs - 86_400_000;

    const minHits = (this.minuteBuckets.get(key) ?? []).filter((t) => t > minCut);
    const dayHits = (this.dayBuckets.get(key) ?? []).filter((t) => t > dayCut);

    if (minHits.length >= this.perMinute) {
      const retryAfter = Math.max(1, Math.ceil((60_000 - (nowMs - minHits[0])) / 1000));
      return { ok: false, reason: "Per-minute chat rate limit reached.", retryAfter };
    }
    if (dayHits.length >= this.dailyCap) {
      const retryAfter = Math.max(1, Math.ceil((86_400_000 - (nowMs - dayHits[0])) / 1000));
      return { ok: false, reason: "Daily chat request cap reached.", retryAfter };
    }

    minHits.push(nowMs);
    dayHits.push(nowMs);
    this.minuteBuckets.set(key, minHits);
    this.dayBuckets.set(key, dayHits);

    // Light bounded cleanup to prevent unbounded growth in long-lived warm instances.
    if (this.minuteBuckets.size > 2000) {
      for (const [k, hits] of this.minuteBuckets) {
        if (hits.every((t) => t <= minCut)) this.minuteBuckets.delete(k);
      }
    }
    return { ok: true, retryAfter: 0 };
  }
}

// Singleton limiter per server runtime instance.
export const sharedRateLimiter = new InMemoryRateLimiter(15, 100);
