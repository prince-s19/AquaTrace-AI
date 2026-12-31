import { CoastalMapClient } from "@/components/CoastalMapClient";
import { getSortedMonths, loadResultsDocument, loadSitesGeoJson, loadWebConfig } from "@/lib/release";

export default function HomePage() {
  const results = loadResultsDocument();
  const sitesGeoJson = loadSitesGeoJson();
  const months = getSortedMonths(results);
  const webConfig = loadWebConfig();

  return (
    <>
      <h1>Coastal risk map</h1>
      <p className="lead">
        Relative proxy screening scores for 24 Bay of Bengal coastal zones. Sentinel-2 does not
        detect microplastic particles; every score carries its composite month, 90% uncertainty
        interval, and evidence grade.
      </p>

      <div className="notice-box" role="note">
        <strong>How to read this map:</strong> Bands ({results.category_cutpoints.p25.toFixed(3)},{" "}
        {results.category_cutpoints.p50.toFixed(3)}, {results.category_cutpoints.p75.toFixed(3)})
        compare sites within the 2025 baseline dataset only. They are not legal limits or beach
        safety ratings. Shape and text repeat every band so colour is never the only cue.
      </div>

      <CoastalMapClient
        results={results}
        sitesGeoJson={sitesGeoJson}
        months={months}
        webConfig={webConfig}
      />
    </>
  );
}
