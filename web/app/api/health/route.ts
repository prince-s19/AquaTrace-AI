import { NextResponse } from "next/server";
import { loadActiveVerifiedModel } from "@/lib/scoring/linear-model";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const HEADERS = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

export async function GET() {
  const loaded = loadActiveVerifiedModel();
  if (!loaded.ok) {
    return NextResponse.json(
      {
        status: "awaiting_model_bundle",
        service: "vercel_same_origin_option_a",
        detail: loaded.error,
        observed_bounds: null,
        feature_means: null,
      },
      { status: 503, headers: HEADERS },
    );
  }

  const { model } = loaded;
  return NextResponse.json(
    {
      status: "healthy",
      service: "vercel_same_origin_option_a",
      model_version: model.modelVersion,
      primary_model: model.primaryModel,
      git_commit_hash: model.gitCommitHash,
      data_window: model.dataWindow,
      artefact_sha256: model.artefactSha256,
      coverage: model.coverage,
      feature_names: model.bundle.feature_names,
      observed_bounds: model.bundle.observed_bounds,
      feature_means: model.bundle.mean,
    },
    { status: 200, headers: HEADERS },
  );
}
