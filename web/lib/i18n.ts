export type Locale = "en" | "ta";

export const MESSAGES = {
  en: {
    skipLink: "Skip to main content",
    navMap: "Coastal risk map",
    navScenario: "Scenario",
    navMethods: "Methods & limits",
    navDownloads: "Downloads",
    navStatus: "Status",
    navAbout: "About",
    freshnessLabel: "Updated monthly (scheduled)",
    latestComposite: "Latest composite",
    releaseLabel: "Release",
    homeTitle: "Coastal risk map",
    homeLead:
      "Relative proxy screening scores for 24 Bay of Bengal coastal zones. Sentinel-2 does not detect microplastic particles; every score carries its composite month, 90% uncertainty interval, and evidence grade.",
    footerDisclaimer:
      "Relative proxy screening scores only. Sentinel-2 does not detect microplastic particles, and scores are not concentrations or health, safety, or regulatory advice.",
    switchLabel: "தமிழ்",
    switchAria: "Switch interface language to Tamil",
  },
  ta: {
    skipLink: "முதன்மை உள்ளடக்கத்திற்குச் செல்லவும்",
    navMap: "கடலோர இடர் வரைபடம்",
    navScenario: "சூழ்நிலை ஆய்வு",
    navMethods: "முறைகள் மற்றும் வரம்புகள்",
    navDownloads: "பதிவிறக்கங்கள்",
    navStatus: "நிலை",
    navAbout: "எங்களைப் பற்றி",
    freshnessLabel: "மாதாந்திர புதுப்பிப்பு (திட்டமிடப்பட்டது)",
    latestComposite: "சமீபத்திய மாதம்",
    releaseLabel: "வெளியீடு",
    homeTitle: "கடலோர இடர் வரைபடம்",
    homeLead:
      "வங்காள விரிகுடாவின் 24 கடலோரப் பகுதிகளுக்கான ஒப்பீட்டு மதிப்பீட்டு எண்கள். Sentinel-2 மைக்ரோபிளாஸ்டிக் துகள்களைக் கண்டறியாது; ஒவ்வொரு மதிப்பீடும் அதன் மாதம், 90% நிச்சயமற்ற இடைவெளி மற்றும் ஆதாரத் தரத்துடன் காட்டப்படுகிறது.",
    footerDisclaimer:
      "ஒப்பீட்டு மதிப்பீட்டு எண்கள் மட்டுமே. Sentinel-2 மைக்ரோபிளாஸ்டிக் துகள்களைக் கண்டறியாது; இது கடற்கரை, உணவு அல்லது சுகாதார ஆலோசனை அல்ல.",
    switchLabel: "EN",
    switchAria: "Switch interface language to English",
  },
} as const;

export type MessageKey = keyof typeof MESSAGES.en;
