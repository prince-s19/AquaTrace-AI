import type { ChatActionLink, ChatLocale, ScreenRouteKey } from "./types";

export interface ScreenGuide {
  titleEn: string;
  titleTa: string;
  summaryEn: string;
  summaryTa: string;
  controlsEn: string[];
  controlsTa: string[];
  limitsEn: string;
  limitsTa: string;
  quickChipsEn: string[];
  quickChipsTa: string[];
  actions: ChatActionLink[];
}

export const SCREEN_GUIDES: Record<ScreenRouteKey, ScreenGuide> = {
  landing: {
    titleEn: "Overview landing page",
    titleTa: "முகப்புப் பக்கம்",
    summaryEn:
      "Introduces AquaTrace AI: Ocean Edition, the 5 coastal strata across 24 Bay of Bengal and Gulf of Mannar sites, and the verified release metrics before entering the map workspace.",
    summaryTa:
      "AquaTrace AI: Ocean Edition அறிமுகம், 24 கடலோர தளங்களின் 5 வகைப் பிரிவுகள் மற்றும் சரிபார்க்கப்பட்ட வெளியீட்டு அளவீடுகள் இந்தப் பக்கத்தில் உள்ளன.",
    controlsEn: [
      "Get Started pill opens the interactive Coastal risk map at /map/.",
      "Pause/Play and slide dots control the illustrative coastal backdrop slideshow (visual backdrop only, never satellite input data).",
      "Read methodology opens /methods/ with limitations listed before validation metrics.",
    ],
    controlsTa: [
      "Get Started பொத்தான் /map/ கடலோர இடர் வரைபடத்தைத் திறக்கும்.",
      "Pause/Play பொத்தான் பின்னணி புகைப்படக் காட்சியைக் கட்டுப்படுத்தும் (இது காட்சிப் பின்னணி மட்டுமே, செயற்கைக்கோள் தரவு அல்ல).",
      "Read methodology பொத்தான் /methods/ பக்கத்தைத் திறக்கும்.",
    ],
    limitsEn:
      "Hero photos are visual backdrops only. Scores come from verified Copernicus Sentinel-2, ERA5, and GloFAS v4.0 records.",
    limitsTa:
      "முகப்புப் படங்கள் காட்சிப் பின்னணி மட்டுமே. மதிப்பெண்கள் சரிபார்க்கப்பட்ட Copernicus தரவுகளிலிருந்து மட்டுமே உருவாக்கப்படுகின்றன.",
    quickChipsEn: [
      "Explain this screen",
      "What does AquaTrace AI measure?",
      "Which release data is loaded?",
      "Can Sentinel-2 detect plastic particles?",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "AquaTrace AI எதை அளவிடுகிறது?",
      "தற்போதைய வெளியீடு எது?",
      "Sentinel-2 பிளாஸ்டிக் துகள்களைக் கண்டறியுமா?",
    ],
    actions: [
      { label: "Open Coastal risk map", href: "/map/" },
      { label: "Read Methods & limits", href: "/methods/" },
    ],
  },
  map: {
    titleEn: "Coastal risk map workspace",
    titleTa: "கடலோர இடர் வரைபடம்",
    summaryEn:
      "Displays 24 verified Bay of Bengal and Gulf of Mannar coastal zones by composite month (2025-01 to 2025-12) using CVD-safe shapes, colour bands, and evidence-grade letters (A, B, or C).",
    summaryTa:
      "24 வங்காள விரிகுடா மற்றும் மன்னார் வளைகுடா தளங்களின் மாதாந்திர ஒப்பீட்டு இடர் மதிப்பெண்களை (2025-01 முதல் 2025-12 வரை) வடிவம், நிறம் மற்றும் ஆதாரத் தரம் (A/B/C) ஆகியவற்றுடன் காட்டுகிறது.",
    controlsEn: [
      "Composite month slider moves through 2025-01 to 2025-12. Months 2025-01 and 2025-02 are unscored because 1-month and 2-month river/rain lags extend before the study window.",
      "Coastal stratum, band, and evidence-grade dropdowns filter the 24 sites on both the map and table.",
      "Interpolated preview starts OFF by default because interpolating between 24 sparse points is visual context only.",
      "Compare site selects 2 sites to inspect score, 90% interval, and grade side by side.",
    ],
    controlsTa: [
      "மாத ஸ்லைடர் 2025-01 முதல் 2025-12 வரை நகரும்; 2025-01, 2025-02 lag காரணமாக மதிப்பிடப்படவில்லை.",
      "வடிகட்டிகள் (stratum, band, grade) வரைபடம் மற்றும் அட்டவணை இரண்டையும் வடிகட்டும்.",
      "Interpolated preview இயல்பாக OFF நிலையில் இருக்கும்.",
      "Compare site இரண்டு தளங்களைப் பக்கவாட்டில் ஒப்பிட உதவும்.",
    ],
    limitsEn:
      "This is a scheduled monthly snapshot, never a real-time feed. Missing cloud-masked composites stay unscored and are never filled with zero.",
    limitsTa:
      "இது திட்டமிடப்பட்ட மாதாந்திரத் தரவுத் தொகுப்பு மட்டுமே. மேகத்தால் மறைந்த மாதங்கள் பூஜ்ஜியமாக நிரப்பப்படாது.",
    quickChipsEn: [
      "Explain this screen",
      "Which sites are Grade C?",
      "Why are 2025-01 and 2025-02 unscored?",
      "Compare Hooghly and Chennai",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "Grade C தளங்கள் எவை?",
      "2025-01, 2025-02 ஏன் மதிப்பிடப்படவில்லை?",
      "Hooghly மற்றும் Chennai ஒப்பிடு",
    ],
    actions: [
      { label: "Methods & limits", href: "/methods/" },
      { label: "Download data", href: "/downloads/" },
    ],
  },
  site_detail: {
    titleEn: "Site detail report",
    titleTa: "தள விவர அறிக்கை",
    summaryEn:
      "Shows the full 12-month history for one coastal zone: latest scored month, 90% conformal prediction interval, evidence grade with reason, feature attribution chart, and a site-specific limitations card.",
    summaryTa:
      "ஒரு கடலோர தளத்தின் 12 மாத வரலாறு, 90% நம்பிக்கை இடைவெளி, ஆதாரத் தரம் மற்றும் அதன் வரம்புகளை இந்தப் பக்கம் காட்டுகிறது.",
    controlsEn: [
      "Interval ring visualizes where the point estimate sits inside its 90% conformal interval.",
      "The 12-month table provides a screen-reader-accessible equivalent of the time-series chart.",
      "What this site record cannot show lists exact site-level limits such as no_gauge_access and cloud-obscured months.",
      "Print or save PDF report creates a clean printable summary without navigation chrome.",
    ],
    controlsTa: [
      "இடைவெளி வளையம் 90% conformal இடைவெளியைக் காட்டுகிறது.",
      "12 மாத அட்டவணை விளக்கப்படத்தின் அணுகக்கூடிய மாற்றாகும்.",
      "Print or save PDF report அச்சுக்கு ஏற்ற சுருக்கத்தை உருவாக்கும்.",
    ],
    limitsEn:
      "Feature attributions show model sensitivity, not causal proof of pollution. Grade C records are downgraded for extrapolation, cloud loss, or river-cell distance.",
    limitsTa:
      "Feature attribution மாதிரி உணர்திறனை மட்டுமே காட்டும்; மாசுபாட்டிற்கான காரண ஆதாரம் அல்ல.",
    quickChipsEn: [
      "Explain this screen",
      "Summarize this site's latest score",
      "What can't this site record show?",
      "Why is this site Grade B or C?",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "இந்தத் தளத்தின் சமீபத்திய மதிப்பெண் என்ன?",
      "இந்தத் தளப் பதிவால் எதைக் காட்ட முடியாது?",
      "இதன் ஆதாரத் தரம் என்ன?",
    ],
    actions: [
      { label: "Back to map", href: "/map/" },
      { label: "Methods & limits", href: "/methods/" },
    ],
  },
  scenario: {
    titleEn: "Scenario sensitivity check",
    titleTa: "சூழ்நிலை உணர்திறன் சோதனை",
    summaryEn:
      "Lets researchers test what-if changes to river discharge or rainfall through the external FastAPI scoring service (Hugging Face Space). It never generates scores inside the browser.",
    summaryTa:
      "ஆற்று நீரோட்டம் அல்லது மழை மாற்றத்தை வெளிப்புற FastAPI சேவையின் வழியாகச் சோதிக்க உதவுகிறது. உலாவியில் எந்த மதிப்பெண்ணும் உருவாக்கப்படாது.",
    controlsEn: [
      "Choose a predictor (same-month river discharge or monthly rainfall) and enter a bounded numeric value.",
      "When NEXT_PUBLIC_SCORING_SERVICE_URL is not configured yet (awaiting H5 Space deployment), the panel displays an honest offline message instead of inventing numbers.",
    ],
    controlsTa: [
      "ஆற்று நீரோட்டம் அல்லது மழை அளவைத் தேர்ந்தெடுத்து மதிப்பை உள்ளிடவும்.",
      "சேவை இணைக்கப்படாத போது எந்தப் போலி மதிப்பெண்ணும் உருவாக்கப்படாது.",
    ],
    limitsEn:
      "Sensitivity checks reflect correlations in the 2025 Ridge model, not causal pollution forecasts.",
    limitsTa:
      "இது 2025 Ridge மாதிரியின் உணர்திறனை மட்டுமே காட்டும்; காரணக் கணிப்பு அல்ல.",
    quickChipsEn: [
      "Explain this screen",
      "Why does the scenario check say offline?",
      "Which model powers AquaTrace AI?",
      "What is RQ4 direction match?",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "சேவை ஏன் offline என்று காட்டுகிறது?",
      "எந்த மாதிரி பயன்படுத்தப்படுகிறது?",
      "RQ4 முடிவு என்ன?",
    ],
    actions: [
      { label: "Check service status", href: "/status/" },
      { label: "Methods & limits", href: "/methods/" },
    ],
  },
  methods: {
    titleEn: "Methods and limitations",
    titleTa: "முறைகள் மற்றும் வரம்புகள்",
    summaryEn:
      "Places limitations before any validation claim. Documents the 11-stage reproducible pipeline, evidence-grade rubric (A/B/C), spatial cross-validation metrics, research questions RQ1–RQ4, and verified Appendix C citations.",
    summaryTa:
      "எந்த முடிவிற்கும் முன்பாக வரம்புகளை விளக்குகிறது. 11 கட்டச் செயல்முறை, A/B/C தரநிலை, spatial CV மற்றும் சரிபார்க்கப்பட்ட மேற்கோள்கள் உள்ளன.",
    controlsEn: [
      "Scroll progress bar tracks reading position across methods sections.",
      "11 pipeline stages detail how Copernicus Sentinel-2, ERA5, and GloFAS v4.0 flow into release/results.json.",
    ],
    controlsTa: [
      "மேல் பட்டை பக்க வாசிப்பு முன்னேற்றத்தைக் காட்டும்.",
      "11 கட்டச் செயல்முறை தரவுப் பயணத்தை விளக்கும்.",
    ],
    limitsEn:
      "XGBoost spatial RMSE (0.035371) did not beat climatology (0.035068), so Ridge (0.034794) is the served model. RQ1 remains untestable with 0 field samples.",
    limitsTa:
      "XGBoost climatology-ஐ விஞ்சாததால் Ridge மாதிரி பயன்படுத்தப்படுகிறது. களத் தரவு இல்லாததால் RQ1 சோதிக்கப்படவில்லை.",
    quickChipsEn: [
      "Explain this screen",
      "Why is Ridge served instead of XGBoost?",
      "Show verified citations",
      "Explain evidence grades A, B, and C",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "XGBoost-க்குப் பதிலாக Ridge ஏன்?",
      "சரிபார்க்கப்பட்ட மேற்கோள்களைக் காட்டு",
      "A, B, C தரங்களை விளக்கு",
    ],
    actions: [
      { label: "Download release files", href: "/downloads/" },
      { label: "Open Coastal risk map", href: "/map/" },
    ],
  },
  downloads: {
    titleEn: "Verified release downloads",
    titleTa: "தரவுப் பதிவிறக்கங்கள்",
    summaryEn:
      "Serves checksum-verified public release files: results.json (288 records), sites.geojson (24 points), aquatrace-results.csv (288 rows), data card, and model card.",
    summaryTa:
      "SHA256 சரிபார்க்கப்பட்ட results.json, sites.geojson, CSV, data card மற்றும் model card கோப்புகளை வழங்குகிறது.",
    controlsEn: [
      "Copy checksum copies the exact SHA256 hash and announces confirmation to screen readers.",
      "All downloads match release/current.json verified at build time.",
    ],
    controlsTa: [
      "Copy checksum பொத்தான் SHA256 மதிப்பை நகலெடுக்கும்.",
      "அனைத்து கோப்புகளும் release/current.json உடன் சரிபார்க்கப்பட்டவை.",
    ],
    limitsEn:
      "Model weights and raw satellite binaries are intentionally excluded from browser downloads. Zenodo DOI will be added only after formal archive publication.",
    limitsTa:
      "மாதிரி எடைகள் மற்றும் மூல செயற்கைக்கோள் கோப்புகள் உலாவியில் வழங்கப்படுவதில்லை.",
    quickChipsEn: [
      "Explain this screen",
      "What files are in the release bundle?",
      "How many rows are scored vs unscored?",
      "Does a Zenodo DOI exist yet?",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "வெளியீட்டில் என்ன கோப்புகள் உள்ளன?",
      "மதிப்பிடப்பட்ட மற்றும் மதிப்பிடப்படாத வரிசைகள் எத்தனை?",
      "Zenodo DOI உள்ளதா?",
    ],
    actions: [
      { label: "System status", href: "/status/" },
      { label: "Open map", href: "/map/" },
    ],
  },
  status: {
    titleEn: "Release & service status",
    titleTa: "வெளியீடு மற்றும் சேவை நிலை",
    summaryEn:
      "Reports the active release pointer, composite date freshness (stale after 45 days), record counts, leakage audit state, and live scoring-service connectivity.",
    summaryTa:
      "தற்போதைய வெளியீட்டுத் தகவல், தரவுப் புதுப்பிப்பு நிலை, தணிக்கை முடிவு மற்றும் scoring service இணைப்பைக் காட்டுகிறது.",
    controlsEn: [
      "Scoring service probe checks /health only when NEXT_PUBLIC_SCORING_SERVICE_URL is configured.",
      "Archive/stale notices trigger automatically if the latest composite exceeds 45 days.",
    ],
    controlsTa: [
      "சேவை இணைக்கப்பட்டிருக்கும் போது மட்டுமே /health சோதனை இயங்கும்.",
      "45 நாட்களுக்கு மேல் ஆனால் பழைய தரவு எச்சரிக்கை காட்டப்படும்.",
    ],
    limitsEn:
      "A failed pipeline run never overwrites the last verified release. Scheduled refresh runs monthly via GitHub Actions.",
    limitsTa:
      "தோல்வியடைந்த ஓட்டம் முந்தைய சரிபார்க்கப்பட்ட வெளியீட்டை மாற்றாது.",
    quickChipsEn: [
      "Explain this screen",
      "Is the current dataset stale?",
      "What is the leakage audit status?",
      "How often is data refreshed?",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "தற்போதைய தரவு பழையதா?",
      "Leakage audit நிலை என்ன?",
      "தரவு எவ்வளவு அடிக்கடி புதுப்பிக்கப்படும்?",
    ],
    actions: [
      { label: "Download release files", href: "/downloads/" },
      { label: "Scenario check", href: "/scenario/" },
    ],
  },
  about: {
    titleEn: "About AquaTrace AI",
    titleTa: "AquaTrace AI பற்றி",
    summaryEn:
      "Covers project mission, responsible communication rules, team ownership (Prince S), open-source credits, and claim boundaries.",
    summaryTa:
      "திட்ட நோக்கம், பொறுப்பான தகவல் விதிகள், குழுத் தகவல் (Prince S) மற்றும் திறந்தமூல ஆதாரங்களைக் காட்டுகிறது.",
    controlsEn: [
      "External links open documentation and repository sources in a new tab.",
    ],
    controlsTa: [
      "வெளிப்புற இணைப்புகள் புதிய தாவலில் திறக்கும்.",
    ],
    limitsEn:
      "Version 1 has no user accounts, cookies, or tracking. Personal alert emails are not collected in the public map.",
    limitsTa:
      "பதிப்பு 1-ல் பயனர் கணக்குகள் அல்லது கண்காணிப்பு இல்லை.",
    quickChipsEn: [
      "Explain this screen",
      "Who maintains AquaTrace AI?",
      "What can AquaTrace AI never claim?",
      "Show verified citations",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "AquaTrace AI-ஐ யார் பராமரிக்கிறார்கள்?",
      "எந்தக் கூற்றுகளைச் செய்யக்கூடாது?",
      "சரிபார்க்கப்பட்ட மேற்கோள்களைக் காட்டு",
    ],
    actions: [
      { label: "Methods & limits", href: "/methods/" },
      { label: "Open map", href: "/map/" },
    ],
  },
  settings: {
    titleEn: "Display & language settings",
    titleTa: "காட்சி மற்றும் மொழி அமைப்புகள்",
    summaryEn:
      "Lets readers switch between Light (Papaya Whip) and Dark (Onyx) themes, opt into Tamil UI (English is default), or reset local browser preferences.",
    summaryTa:
      "Light/Dark தீம், தமிழ்/ஆங்கில மொழி மாற்றம் மற்றும் உள்ளூர் அமைப்புகளை மீட்டமைக்க உதவுகிறது.",
    controlsEn: [
      "Language toggle switches the interface between English and Tamil without losing your scroll position.",
      "Preferences are stored locally in browser localStorage only.",
    ],
    controlsTa: [
      "மொழி மாற்றம் பக்க நிலையை மாற்றாமல் செயல்படும்.",
      "அமைப்புகள் உங்கள் உலாவியில் மட்டுமே சேமிக்கப்படும்.",
    ],
    limitsEn:
      "Changing language or theme does not alter any underlying scientific score, interval, or release hash.",
    limitsTa:
      "மொழி அல்லது தீம் மாற்றம் எந்த மதிப்பெண்ணையும் மாற்றாது.",
    quickChipsEn: [
      "Explain this screen",
      "Are settings sent to a server?",
      "How do I switch back to English?",
      "Open Coastal risk map",
    ],
    quickChipsTa: [
      "இந்தப் பக்கத்தை விளக்கு",
      "அமைப்புகள் சேவையகத்திற்கு அனுப்பப்படுமா?",
      "ஆங்கிலத்திற்கு மாறுவது எப்படி?",
      "வரைபடத்தைத் திற",
    ],
    actions: [
      { label: "Open Coastal risk map", href: "/map/" },
    ],
  },
  other: {
    titleEn: "AquaTrace AI web workspace",
    titleTa: "AquaTrace AI தளம்",
    summaryEn:
      "You are inside the AquaTrace AI: Ocean Edition coastal proxy screening workspace covering 24 Bay of Bengal and Gulf of Mannar sites.",
    summaryTa:
      "நீங்கள் AquaTrace AI: Ocean Edition தளத்தில் இருக்கிறீர்கள்.",
    controlsEn: ["Use the navigation rail (or bottom bar on mobile) to open Map, Scenario, Methods, Data, Status, or About."],
    controlsTa: ["Map, Scenario, Methods, Data, Status, About பக்கங்களுக்குச் செல்ல வழிசெலுத்தல் பட்டையைப் பயன்படுத்தவும்."],
    limitsEn: "All scores are Level 0 relative proxy indicators with 90% conformal intervals and honest evidence grades.",
    limitsTa: "அனைத்து மதிப்பெண்களும் Level 0 ஒப்பீட்டுக் குறியீடுகள் மட்டுமே.",
    quickChipsEn: [
      "What does AquaTrace AI measure?",
      "Which sites are Grade C?",
      "Explain evidence grades A, B, and C",
    ],
    quickChipsTa: [
      "AquaTrace AI எதை அளவிடுகிறது?",
      "Grade C தளங்கள் எவை?",
      "A, B, C தரங்களை விளக்கு",
    ],
    actions: [{ label: "Open Coastal risk map", href: "/map/" }],
  },
};

export function formatScreenGuidePassage(routeKey: ScreenRouteKey, locale: ChatLocale): string {
  const g = SCREEN_GUIDES[routeKey] ?? SCREEN_GUIDES.other;
  if (locale === "ta") {
    return `${g.titleTa}: ${g.summaryTa} கட்டுப்பாடுகள்: ${g.controlsTa.join(" ")} வரம்பு: ${g.limitsTa}`;
  }
  return `${g.titleEn}: ${g.summaryEn} Controls: ${g.controlsEn.join(" ")} Key limit: ${g.limitsEn}`;
}
