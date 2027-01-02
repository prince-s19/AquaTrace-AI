import fs from "node:fs";
import path from "node:path";
import type { ResultRecord, ResultsDocument, SitesGeoJson } from "../types";
import { SCREEN_GUIDES, formatScreenGuidePassage } from "./screen-guides";
import type {
  ChatActionLink,
  ChatLocale,
  CompareSiteSnapshot,
  ScreenContext,
  ScreenRouteKey,
} from "./types";

const MONTH_RE = /\b(20\d{2})-(0[1-9]|1[0-2])\b/;

export const SITE_ALIASES: Record<string, string[]> = {
  hooghly_mouth: ["hooghly", "hugli", "sagar", "haldia"],
  mahanadi_false_point: ["mahanadi", "false point", "paradip"],
  godavari_kakinada: ["godavari", "kakinada"],
  krishna_machilipatnam: ["krishna", "machilipatnam"],
  subarnarekha_mouth: ["subarnarekha", "talsari"],
  rasulpur_mouth: ["rasulpur", "digha"],
  rushikulya_estuary: ["rushikulya"],
  vamsadhara_estuary: ["vamsadhara", "kalingapatnam"],
  gosthani_estuary: ["gosthani", "bheemunipatnam", "bheemili"],
  pennar_estuary: ["pennar", "nellore"],
  cauvery_poompuhar: ["cauvery", "kaveri", "poompuhar"],
  chilika_lagoon_mouth: ["chilika", "chilka"],
  bidyadhari_mangrove: ["bidyadhari"],
  matla_mangrove: ["matla", "sundarbans"],
  bhitarkanika_mangrove: ["bhitarkanika"],
  pichavaram_mangrove: ["pichavaram", "chidambaram"],
  visakhapatnam_port: ["visakhapatnam", "vizag"],
  chennai_ennore: ["chennai", "ennore"],
  puducherry_coast: ["puducherry", "pondicherry"],
  thoothukudi_port: ["thoothukudi", "tuticorin"],
  ganjam_sonapur: ["ganjam", "sonapur"],
  srikakulam_baruva: ["srikakulam", "baruva"],
  nagapattinam_velankanni: ["nagapattinam", "velankanni"],
  puri_balukhand: ["puri", "balukhand"],
};

const OUT_OF_SCOPE_CITIES = [
  "mumbai",
  "goa",
  "kochi",
  "kerala",
  "mangalore",
  "surat",
  "karachi",
  "colombo",
  "singapore",
  "california",
  "miami",
  "london",
];

interface ChatConfigDoc {
  constants: Record<string, { value: unknown }>;
}

interface VerifiedCitation {
  id: string;
  author_key: string;
  year: number;
  label: string;
}

export interface RetrievalContext {
  status: "found" | "not_found";
  topic:
    | "screen_guide"
    | "compare"
    | "site"
    | "ranking"
    | "citations"
    | "methods"
    | "greeting"
    | "unknown_place";
  releaseVersion: string;
  latestMonth: string;
  isStale: boolean;
  ageDays: number;
  passages: string[];
  allowedNumbers: Set<number>;
  citations: string[];
  actions: ChatActionLink[];
  compareCards?: CompareSiteSnapshot[];
  notFoundReason?: string;
}

interface LoadedData {
  resultsDoc: ResultsDocument;
  sitesGeo: SitesGeoJson;
  runRecord: Record<string, unknown>;
  uncertainty: Record<string, unknown>;
  chatCfg: Record<string, unknown>;
  siteNames: Record<string, string>;
  months: string[];
  latestMonth: string;
}

let cachedData: LoadedData | null = null;

function readJsonSafe(absPath: string): unknown {
  return JSON.parse(fs.readFileSync(absPath, "utf8"));
}

export function loadGroundingData(): LoadedData {
  if (cachedData) return cachedData;

  const cwd = process.cwd();
  const resultsPath = path.join(cwd, "public", "release", "results.json");
  const geoPath = path.join(cwd, "public", "release", "sites.geojson");
  const runRecPath = path.join(cwd, "lib", "chat-grounding", "run_record.json");
  const uncertPath = path.join(cwd, "lib", "chat-grounding", "uncertainty_report.json");
  const chatCfgPath = path.join(cwd, "lib", "chat-grounding", "chat-config.json");

  const resultsDoc = readJsonSafe(resultsPath) as ResultsDocument;
  const sitesGeo = readJsonSafe(geoPath) as SitesGeoJson;
  const runRecord = readJsonSafe(runRecPath) as Record<string, unknown>;
  const uncertainty = readJsonSafe(uncertPath) as Record<string, unknown>;
  const chatCfgRaw = readJsonSafe(chatCfgPath) as ChatConfigDoc;

  const chatCfg: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(chatCfgRaw.constants)) {
    chatCfg[k] = v.value;
  }

  const siteNames: Record<string, string> = {};
  for (const f of sitesGeo.features) {
    siteNames[f.properties.site_id] = f.properties.name;
  }
  const months = Array.from(new Set(resultsDoc.records.map((r) => r.date))).sort();
  const latestMonth = months[months.length - 1] ?? "2025-12";

  cachedData = {
    resultsDoc,
    sitesGeo,
    runRecord,
    uncertainty,
    chatCfg,
    siteNames,
    months,
    latestMonth,
  };
  return cachedData;
}

export function computeStaleStatus(
  latestYearMonth: string,
  staleAfterDays: number,
  referenceDateIso?: string,
): { isStale: boolean; ageDays: number } {
  const [yr, mo] = latestYearMonth.split("-").map(Number);
  const latestEndMs = Date.UTC(yr, mo, 0);
  const refMs = referenceDateIso ? Date.parse(referenceDateIso) : Date.now();
  const ageDays = Math.max(0, Math.floor((refMs - latestEndMs) / (1000 * 60 * 60 * 24)));
  return { isStale: ageDays > staleAfterDays, ageDays };
}

function addAllowedNumber(target: Set<number>, value: unknown): void {
  if (typeof value !== "number" || !Number.isFinite(value)) return;
  target.add(value);
  target.add(Number(value.toFixed(6)));
  target.add(Number(value.toFixed(4)));
  target.add(Number(value.toFixed(3)));
  target.add(Number(value.toFixed(2)));
  target.add(Number(value.toFixed(1)));
  target.add(Math.round(value));
}

function addRecordNumbers(target: Set<number>, rec: ResultRecord): void {
  const [yr, mo] = rec.date.split("-").map(Number);
  if (Number.isFinite(yr)) target.add(yr);
  if (Number.isFinite(mo)) target.add(mo);
  addAllowedNumber(target, rec.score);
  addAllowedNumber(target, rec.interval_low);
  addAllowedNumber(target, rec.interval_high);
  addAllowedNumber(target, rec.category_margin);
  addAllowedNumber(target, rec.coverage);
  addAllowedNumber(target, rec.coverage * 100);
  addAllowedNumber(target, rec.scene_count);
  addAllowedNumber(target, rec.target_level);
  if (rec.cloud_fraction !== null) {
    addAllowedNumber(target, rec.cloud_fraction);
    addAllowedNumber(target, rec.cloud_fraction * 100);
  }
}

export function matchSiteIds(qLow: string, siteNames: Record<string, string>): string[] {
  const found: Array<{ id: string; pos: number }> = [];
  const seen = new Set<string>();

  for (const id of Object.keys(siteNames)) {
    const pos = qLow.indexOf(id);
    if (pos !== -1 && !seen.has(id)) {
      seen.add(id);
      found.push({ id, pos });
    }
  }
  for (const [id, aliases] of Object.entries(SITE_ALIASES)) {
    if (seen.has(id) || !siteNames[id]) continue;
    let bestPos = -1;
    for (const alias of aliases) {
      const idx = qLow.indexOf(alias);
      if (idx !== -1 && (bestPos === -1 || idx < bestPos)) {
        bestPos = idx;
      }
    }
    if (bestPos !== -1) {
      seen.add(id);
      found.push({ id, pos: bestPos });
    }
  }
  return found.sort((a, b) => a.pos - b.pos).map((f) => f.id);
}

function summarizeRecord(rec: ResultRecord, siteName: string): string {
  if (rec.score === null) {
    const reason =
      rec.date === "2025-01" || rec.date === "2025-02"
        ? "boundary lag before the 2025 study start window"
        : "no clear cloud-free Sentinel-2 composite";
    return (
      `${siteName} (${rec.date}): UNSCORED (${reason}). Evidence grade ${rec.evidence_grade} ` +
      `(${rec.evidence_reason}). Discharge source: ${rec.discharge_source}. Missing data is never filled with zero.`
    );
  }
  const cloudText = rec.cloud_fraction === null ? "not available" : `${rec.cloud_fraction.toFixed(2)} (${Math.round(rec.cloud_fraction * 100)}%)`;
  const uncertainty =
    rec.evidence_grade === "C"
      ? " Treat this Grade C record as uncertain (extrapolated or limited data)."
      : "";
  return (
    `${siteName} (${rec.date}): relative proxy score ${rec.score.toFixed(3)} ` +
    `(exact ${rec.score.toFixed(6)}), 90% conformal interval ${rec.interval_low?.toFixed(3)} to ${rec.interval_high?.toFixed(3)}, ` +
    `band ${rec.category}, evidence grade ${rec.evidence_grade} (${rec.evidence_reason}). ` +
    `Scenes used: ${rec.scene_count}, cloud fraction: ${cloudText}, discharge source: ${rec.discharge_source}.${uncertainty}`
  );
}

function resolveRouteKey(screen?: ScreenContext): ScreenRouteKey {
  if (screen?.routeKey) return screen.routeKey;
  const p = (screen?.pathname ?? "/").toLowerCase();
  if (p === "/" || p === "") return "landing";
  if (p.startsWith("/map")) return "map";
  if (p.startsWith("/sites/")) return "site_detail";
  if (p.startsWith("/scenario")) return "scenario";
  if (p.startsWith("/methods")) return "methods";
  if (p.startsWith("/downloads")) return "downloads";
  if (p.startsWith("/status")) return "status";
  if (p.startsWith("/about")) return "about";
  if (p.startsWith("/settings")) return "settings";
  return "other";
}

function pickRecord(records: ResultRecord[], siteId: string, requestedMonth: string | null): ResultRecord | null {
  const rows = records.filter((r) => r.site_id === siteId).sort((a, b) => a.date.localeCompare(b.date));
  if (rows.length === 0) return null;
  if (requestedMonth) {
    return rows.find((r) => r.date === requestedMonth) ?? null;
  }
  const scored = rows.filter((r) => r.score !== null);
  return scored.length > 0 ? scored[scored.length - 1] : rows[rows.length - 1];
}

export function retrieveContext(
  question: string,
  screen?: ScreenContext,
  locale: ChatLocale = "en",
  referenceDateIso?: string,
): RetrievalContext {
  const data = loadGroundingData();
  const qLow = question.toLowerCase();
  const staleAfter = Number(data.chatCfg.stale_after_days ?? 45);
  const { isStale, ageDays } = computeStaleStatus(data.latestMonth, staleAfter, referenceDateIso);
  const releaseVersion = data.resultsDoc.release_version;
  const verifiedCitations = (data.chatCfg.verified_citations ?? []) as VerifiedCitation[];
  const defaultCitations = [`release/results.json (${releaseVersion})`];

  const records = data.resultsDoc.records;
  const scoredCount = records.filter((r) => r.score !== null).length;
  const unscoredCount = records.length - scoredCount;
  const cloudZeroCount = records.filter((r) => r.scene_count === 0).length;
  const gradeCounts = { A: 0, B: 0, C: 0 };
  for (const r of records) {
    if (r.evidence_grade === "A") gradeCounts.A += 1;
    else if (r.evidence_grade === "B") gradeCounts.B += 1;
    else if (r.evidence_grade === "C") gradeCounts.C += 1;
  }

  const allowedNumbers = new Set<number>([
    ageDays,
    staleAfter,
    data.sitesGeo.features.length,
    records.length,
    scoredCount,
    unscoredCount,
    cloudZeroCount,
    gradeCounts.A,
    gradeCounts.B,
    gradeCounts.C,
    90,
    85,
    95,
    100,
    45,
    15,
    20,
    50,
    194,
    2025,
    2026,
    2027,
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
  ]);
  addAllowedNumber(allowedNumbers, data.resultsDoc.category_cutpoints.p25);
  addAllowedNumber(allowedNumbers, data.resultsDoc.category_cutpoints.p50);
  addAllowedNumber(allowedNumbers, data.resultsDoc.category_cutpoints.p75);

  const routeKey = resolveRouteKey(screen);
  const activeSiteId =
    screen?.siteId && data.siteNames[screen.siteId] ? screen.siteId : undefined;
  const monthMatch = MONTH_RE.exec(qLow);
  const requestedMonth = monthMatch
    ? `${monthMatch[1]}-${monthMatch[2]}`
    : screen?.selectedMonth && MONTH_RE.test(screen.selectedMonth)
      ? screen.selectedMonth
      : null;

  // 0. Greetings / capability help
  if (/^(hi|hello|hey|vanakkam|help|who are you|what can you do)\b|வணக்கம்|உதவி/i.test(qLow) && qLow.length < 48) {
    return {
      status: "found",
      topic: "greeting",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages: [
        locale === "ta"
          ? `நான் Beacon — AquaTrace AI-இன் சரிபார்க்கப்பட்ட கடலோர வழிகாட்டி. நான் release ${releaseVersion} (கடைசி மாதம் ${data.latestMonth}) மற்றும் 24 தளங்களின் உண்மையான தரவுகளில் இருந்து மட்டுமே பதிலளிப்பேன். எந்தப் பக்கத்தையும் விளக்கவோ, இரண்டு தளங்களை ஒப்பிடவோ, அல்லது முறைகளை விளக்கவோ என்னைக் கேட்கலாம்.`
          : `I am Beacon, AquaTrace AI's grounded coastal guide. I answer strictly from release ${releaseVersion} (latest composite ${data.latestMonth}), the 24 verified Bay of Bengal and Gulf of Mannar sites, methodology docs, and the screen you are currently viewing. Ask me to explain this screen, look up or compare sites, or clarify any score, grade, or limitation.`,
      ],
      allowedNumbers,
      citations: defaultCitations,
      actions: SCREEN_GUIDES[routeKey].actions,
    };
  }

  // 1. Out-of-coverage cities
  const matchedSites = matchSiteIds(qLow, data.siteNames);
  if (matchedSites.length === 0 && OUT_OF_SCOPE_CITIES.some((c) => qLow.includes(c))) {
    return {
      status: "not_found",
      topic: "unknown_place",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages: [],
      allowedNumbers,
      citations: defaultCitations,
      actions: [{ label: "View all 24 sites on map", href: "/map/" }],
      notFoundReason:
        locale === "ta"
          ? "அந்த இடம் AquaTrace AI-இன் 24 வங்காள விரிகுடா மற்றும் மன்னார் வளைகுடா தளங்களின் வரம்பிற்கு வெளியே உள்ளது."
          : "That location is outside the 24 verified Bay of Bengal and Gulf of Mannar coastal zones covered by AquaTrace AI.",
    };
  }

  // 2. Screen-aware walkthrough ("explain this screen", "what am I looking at", etc.)
  const isScreenQuestion =
    /explain (this|the) (screen|page|view|tab)|what am i looking at|guide me|walkthrough|how to use this|what do these (filters|controls|buttons)|what does this (screen|page) show|இந்தப் பக்கத்தை|இந்த பக்கம்|வழிகாட்டி/i.test(
      qLow,
    );
  if (isScreenQuestion) {
    const passages: string[] = [formatScreenGuidePassage(routeKey, locale)];
    const actions: ChatActionLink[] = [...SCREEN_GUIDES[routeKey].actions];

    if (routeKey === "map" && screen) {
      const filterBits: string[] = [];
      if (screen.selectedMonth) filterBits.push(`month ${screen.selectedMonth}`);
      if (screen.stratumFilter && screen.stratumFilter !== "all") {
        filterBits.push(`stratum ${screen.stratumFilter}`);
      }
      if (screen.categoryFilter && screen.categoryFilter !== "all") {
        filterBits.push(`band ${screen.categoryFilter}`);
      }
      if (screen.gradeFilter && screen.gradeFilter !== "all") {
        filterBits.push(`grade ${screen.gradeFilter}`);
      }
      if (typeof screen.visibleSiteCount === "number") {
        allowedNumbers.add(screen.visibleSiteCount);
        filterBits.push(`${screen.visibleSiteCount} of ${data.sitesGeo.features.length} sites visible`);
      }
      if (screen.interpolatedPreviewOn) {
        filterBits.push("interpolated preview ON (visual context only, not observed measurements)");
      }
      if (filterBits.length > 0) {
        passages.push(`Current screen state: ${filterBits.join(", ")}.`);
      }
      if (activeSiteId) {
        const rec = pickRecord(records, activeSiteId, requestedMonth);
        if (rec) {
          addRecordNumbers(allowedNumbers, rec);
          passages.push(`Selected site on map — ${summarizeRecord(rec, data.siteNames[activeSiteId])}`);
          actions.unshift({
            label: `Open ${data.siteNames[activeSiteId]} report`,
            href: `/sites/${activeSiteId}/`,
          });
        }
      }
    }

    if (routeKey === "site_detail" && activeSiteId) {
      const rec = pickRecord(records, activeSiteId, requestedMonth);
      if (rec) {
        addRecordNumbers(allowedNumbers, rec);
        passages.push(`Active site record — ${summarizeRecord(rec, data.siteNames[activeSiteId])}`);
      }
      const siteRows = records.filter((r) => r.site_id === activeSiteId);
      const cloudy = siteRows.filter((r) => r.scene_count === 0).map((r) => r.date);
      if (cloudy.length > 0) {
        passages.push(`Cloud-masked months with zero clear scenes at this site: ${cloudy.join(", ")}.`);
      }
    }

    if (routeKey === "scenario" && screen?.scenarioFeatureKey) {
      passages.push(
        `Scenario form is currently set to feature ${screen.scenarioFeatureKey}. No scenario score is computed in the browser; scoring runs only on the external FastAPI service once H5 is connected.`,
      );
    }

    return {
      status: "found",
      topic: "screen_guide",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages,
      allowedNumbers,
      citations: defaultCitations,
      actions: actions.slice(0, 3),
    };
  }

  // 3. Two-site comparison (explicitly named OR active compare list on /map/)
  const isCompareIntent =
    matchedSites.length >= 2 ||
    (/\bcompare\b|ஒப்பிடு/i.test(qLow) && (screen?.compareSiteIds?.length ?? 0) >= 2);
  if (isCompareIntent) {
    const pairIds =
      matchedSites.length >= 2
        ? matchedSites.slice(0, 2)
        : (screen?.compareSiteIds ?? []).filter((id) => data.siteNames[id]).slice(0, 2);

    if (pairIds.length === 2) {
      const month = monthMatch ? `${monthMatch[1]}-${monthMatch[2]}` : requestedMonth;
      const compareCards: CompareSiteSnapshot[] = [];
      const passages: string[] = [];
      const actions: ChatActionLink[] = [];

      for (const sid of pairIds) {
        const rec = pickRecord(records, sid, month);
        if (!rec) continue;
        addRecordNumbers(allowedNumbers, rec);
        passages.push(summarizeRecord(rec, data.siteNames[sid]));
        compareCards.push({
          siteId: sid,
          siteName: data.siteNames[sid],
          date: rec.date,
          score: rec.score,
          intervalLow: rec.interval_low,
          intervalHigh: rec.interval_high,
          category: rec.category,
          evidenceGrade: rec.evidence_grade,
          evidenceReason: rec.evidence_reason,
        });
        actions.push({ label: `Open ${data.siteNames[sid]}`, href: `/sites/${sid}/` });
      }
      if (compareCards.length === 2) {
        passages.push(
          "Comparison note: scores are relative 2025 proxy bands with 90% conformal intervals, not particle concentrations or safety rankings.",
        );
        return {
          status: "found",
          topic: "compare",
          releaseVersion,
          latestMonth: data.latestMonth,
          isStale,
          ageDays,
          passages,
          allowedNumbers,
          citations: defaultCitations,
          actions,
          compareCards,
        };
      }
    }
  }

  // 4. Site-specific lookup (named site OR pronoun like "this site" on site_detail/map)
  const pronounSite =
    /\b(this site|this location|this coast|here|this record|it|its)\b|இந்தத் தளம்|இந்த தள/i.test(qLow)
      ? activeSiteId
      : undefined;
  const targetSiteId = matchedSites[0] ?? pronounSite;
  if (targetSiteId && data.siteNames[targetSiteId]) {
    const siteRows = records
      .filter((r) => r.site_id === targetSiteId)
      .sort((a, b) => a.date.localeCompare(b.date));
    const explicitMonth = monthMatch ? `${monthMatch[1]}-${monthMatch[2]}` : null;
    const chosenMonth = explicitMonth ?? (routeKey === "map" ? requestedMonth : null);

    const rec = pickRecord(records, targetSiteId, chosenMonth);
    if (!rec) {
      return {
        status: "not_found",
        topic: "site",
        releaseVersion,
        latestMonth: data.latestMonth,
        isStale,
        ageDays,
        passages: [],
        allowedNumbers,
        citations: defaultCitations,
        actions: [{ label: `Open ${data.siteNames[targetSiteId]}`, href: `/sites/${targetSiteId}/` }],
        notFoundReason: `No record exists for ${data.siteNames[targetSiteId]} in ${chosenMonth}. Available months are ${data.months[0]} to ${data.months[data.months.length - 1]}.`,
      };
    }

    addRecordNumbers(allowedNumbers, rec);
    const cloudyMonths = siteRows.filter((r) => r.scene_count === 0).map((r) => r.date);
    const unscoredMonths = siteRows.filter((r) => r.score === null).map((r) => r.date);
    const passages = [summarizeRecord(rec, data.siteNames[targetSiteId])];

    if (/cannot|can't|limit|missing|cloud|unscored|gauge|why/i.test(qLow)) {
      passages.push(
        `Site limits for ${data.siteNames[targetSiteId]}: target level ${rec.target_level} (uncalibrated Level 0 proxy, no field microplastic samples), ` +
          `discharge source ${rec.discharge_source} (no_gauge_access for direct river gauges). ` +
          (unscoredMonths.length > 0 ? `Unscored months: ${unscoredMonths.join(", ")}. ` : "") +
          (cloudyMonths.length > 0 ? `Cloud-obscured months (0 clear scenes): ${cloudyMonths.join(", ")}.` : "Every month had at least 1 clear scene."),
      );
    }

    return {
      status: "found",
      topic: "site",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages,
      allowedNumbers,
      citations: defaultCitations,
      actions: [
        { label: `Open ${data.siteNames[targetSiteId]} report`, href: `/sites/${targetSiteId}/` },
        { label: "View Methods & limits", href: "/methods/" },
      ],
    };
  }

  // 5. Ranking / aggregate queries across the active month or full release
  if (/\b(highest|lowest|top|bottom|grade c|grade a|grade b|unscored|cloudiest|cloudy|how many sites|how many rows|scored rows|which sites)\b|அதிக|குறைந்த|Grade C/i.test(qLow)) {
    const targetMonth = monthMatch ? `${monthMatch[1]}-${monthMatch[2]}` : requestedMonth ?? data.latestMonth;
    const monthRows = records.filter((r) => r.date === targetMonth);
    const scoredRows = monthRows
      .filter((r) => r.score !== null)
      .sort((a, b) => (b.score ?? 0) - (a.score ?? 0));

    const gradeCSiteIds = Array.from(
      new Set(records.filter((r) => r.evidence_grade === "C").map((r) => r.site_id)),
    );
    const gradeCLabels = gradeCSiteIds.map((id) => data.siteNames[id] ?? id);

    const passages: string[] = [
      `Release ${releaseVersion} has ${data.sitesGeo.features.length} sites and ${records.length} monthly rows (${scoredCount} scored, ${unscoredCount} unscored boundary lag rows, ${cloudZeroCount} zero-scene cloud composites). Grade counts across all 288 rows: A=${gradeCounts.A}, B=${gradeCounts.B}, C=${gradeCounts.C}.`,
      `Grade C sites (downgraded for extrapolation, >50% cloud loss, or >15 km GloFAS distance): ${gradeCLabels.length > 0 ? gradeCLabels.join(", ") : "none"}.`,
    ];

    const actions: ChatActionLink[] = [{ label: "Open Coastal risk map", href: "/map/" }];
    if (scoredRows.length > 0) {
      const top = scoredRows.slice(0, 3);
      const low = scoredRows.slice(-2);
      for (const r of [...top, ...low]) addRecordNumbers(allowedNumbers, r);
      passages.push(
        `In ${targetMonth}, highest relative proxy scores: ${top
          .map((r) => `${data.siteNames[r.site_id]} (${r.score?.toFixed(3)}, Grade ${r.evidence_grade})`)
          .join("; ")}.`,
      );
      passages.push(
        `In ${targetMonth}, lowest relative proxy scores: ${low
          .map((r) => `${data.siteNames[r.site_id]} (${r.score?.toFixed(3)}, Grade ${r.evidence_grade})`)
          .join("; ")}.`,
      );
      actions.unshift({
        label: `Inspect ${data.siteNames[top[0].site_id]}`,
        href: `/sites/${top[0].site_id}/`,
      });
    } else {
      passages.push(
        `In ${targetMonth}, all ${monthRows.length} sites are unscored (1-month and 2-month river/rain lags extend before 2025-01).`,
      );
    }

    return {
      status: "found",
      topic: "ranking",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages,
      allowedNumbers,
      citations: defaultCitations,
      actions,
    };
  }

  // 6. Verified Appendix C citations
  if (/\b(citation|reference|paper|biermann|sebille|nechad|banik|doi|zenodo|licence|license)\b/i.test(qLow)) {
    for (const c of verifiedCitations) allowedNumbers.add(c.year);
    allowedNumbers.add(10);
    allowedNumbers.add(5364);
    allowedNumbers.add(15);
    allowedNumbers.add(23003);
    allowedNumbers.add(114);
    allowedNumbers.add(854);
    allowedNumbers.add(866);
    allowedNumbers.add(342);
    allowedNumbers.add(123036);
    return {
      status: "found",
      topic: "citations",
      releaseVersion,
      latestMonth: data.latestMonth,
      isStale,
      ageDays,
      passages: [
        `Verified Appendix C references only: ${verifiedCitations.map((c) => c.label).join("; ")}.`,
        "Zenodo DOI is pending manual publication of release tag v0.2.0-level0-provisional; no placeholder DOI is shown.",
      ],
      allowedNumbers,
      citations: verifiedCitations.map((c) => c.label),
      actions: [
        { label: "Methods & citations", href: "/methods/" },
        { label: "Downloads & cards", href: "/downloads/" },
      ],
    };
  }

  // 7. Default grounded methods / metrics / release / project guide answer
  const metrics = (data.runRecord.metrics ?? {}) as Record<string, Record<string, unknown>>;
  const rq = (data.runRecord.rq_evaluation ?? {}) as Record<string, Record<string, unknown>>;
  const rq2 = rq.RQ2 ?? {};
  const rq3Ridge = (data.uncertainty.rq3_conformal_ridge ?? {}) as Record<string, unknown>;
  const rq4Ridge = (data.uncertainty.rq4_direction_ridge ?? {}) as Record<string, unknown>;
  const rq4Xgb = (data.uncertainty.rq4_direction_xgboost ?? {}) as Record<string, unknown>;

  for (const obj of [
    metrics.spatial_cv_ridge,
    metrics.spatial_cv_random_forest,
    metrics.spatial_cv_climatology,
    metrics.spatial_cv_xgboost,
    rq2,
    rq3Ridge,
    rq4Ridge,
    rq4Xgb,
  ]) {
    if (!obj) continue;
    for (const val of Object.values(obj)) {
      if (typeof val === "number") addAllowedNumber(allowedNumbers, val);
    }
  }

  const passages = [
    `Release ${releaseVersion} covers 24 coastal sites across 2025-01 to 2025-12 (${records.length} rows: ${scoredCount} scored, ${unscoredCount} unscored boundary lag rows, ${cloudZeroCount} zero-scene cloud composites). Leakage audit status: ${data.resultsDoc.leakage_audit_status}. Freshness schedule: ${data.resultsDoc.data_freshness_label}.`,
    `Data freshness status: ${isStale ? `archive/stale snapshot (${ageDays} days since end of ${data.latestMonth}, threshold ${staleAfter} days)` : `within ${staleAfter}-day threshold (${ageDays} days since end of ${data.latestMonth})`}.`,
    `Evidence grades: A=${gradeCounts.A} (no in-situ field samples yet), B=${gradeCounts.B} (satellite + GloFAS v4.0 only), C=${gradeCounts.C} (downgraded for extrapolation, >50% cloud loss, or >15 km ungauged GloFAS distance).`,
    `Spatial block CV (n=194): Ridge RMSE ${metrics.spatial_cv_ridge?.rmse} (served primary model), Random Forest RMSE ${metrics.spatial_cv_random_forest?.rmse}, Climatology RMSE ${metrics.spatial_cv_climatology?.rmse}, XGBoost RMSE ${metrics.spatial_cv_xgboost?.rmse} (flagged: did not beat climatology).`,
    `Research questions: RQ1 not testable (0 field records); RQ2 optimism gap ${rq2.random_vs_spatial_gap_pct}% (below 20% threshold); RQ3 90% conformal coverage Ridge ${rq3Ridge.empirical_coverage_pct}% (${rq3Ridge.covered_count}/${rq3Ridge.n}); RQ4 discharge direction Ridge ${rq4Ridge.direction_match_pct}% vs XGBoost ${rq4Xgb.direction_match_pct}% (directional sanity check only, not causal proof).`,
    "Claim boundaries: Sentinel-2 does not detect microplastic particles. Scores are relative Level 0 optical proxy bands, never concentrations or beach/seafood safety advice. Owner: Prince S.",
    `Current screen (${SCREEN_GUIDES[routeKey].titleEn}): ${SCREEN_GUIDES[routeKey].summaryEn}`,
  ];

  return {
    status: "found",
    topic: "methods",
    releaseVersion,
    latestMonth: data.latestMonth,
    isStale,
    ageDays,
    passages,
    allowedNumbers,
    citations: defaultCitations,
    actions: SCREEN_GUIDES[routeKey].actions,
  };
}
