import { ScenarioPanel } from "@/components/ScenarioPanel";

export default function ScenarioPage() {
  return (
    <>
      <h1>Scenario sensitivity check</h1>
      <p className="lead">
        Explore how the Ridge screening model responds when one hydro-meteorological input changes
        within its observed range. Outputs are sensitivity checks only — never forecasts or causal
        proof of pollution sources.
      </p>
      <ScenarioPanel />
    </>
  );
}
