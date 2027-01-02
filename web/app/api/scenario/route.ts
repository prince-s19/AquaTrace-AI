import crypto from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { loadActiveVerifiedModel, runScenarioCheck } from "@/lib/scoring/linear-model";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const MAX_BODY_BYTES = 4096;
const RATE_LIMIT_PER_MIN = 20;
const HEADERS = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

const buckets = new Map<string, number[]>();

function checkRateLimit(clientKey: string): { ok: boolean; retryAfter: number } {
  const hash = crypto.createHash("sha256").update(clientKey).digest("hex").slice(0, 16);
  const now = Date.now();
  const cutoff = now - 60_000;
  const hits = (buckets.get(hash) ?? []).filter((t) => t > cutoff);
  if (hits.length >= RATE_LIMIT_PER_MIN) {
    return { ok: false, retryAfter: Math.max(1, Math.ceil((60_000 - (now - hits[0])) / 1000)) };
  }
  hits.push(now);
  buckets.set(hash, hits);
  return { ok: true, retryAfter: 0 };
}

interface ScenarioPayload {
  base_features?: Record<string, number>;
  change?: { feature?: string; new_value?: number };
}

export async function POST(request: NextRequest) {
  const contentLength = Number(request.headers.get("content-length") ?? "0");
  if (Number.isFinite(contentLength) && contentLength > MAX_BODY_BYTES) {
    return NextResponse.json(
      { detail: "Request body too large." },
      { status: 413, headers: HEADERS },
    );
  }

  const forwarded = request.headers.get("x-forwarded-for") ?? "";
  const clientIp = forwarded.split(",")[0]?.trim() || request.headers.get("x-real-ip") || "local";
  const rl = checkRateLimit(clientIp);
  if (!rl.ok) {
    return NextResponse.json(
      { detail: `Rate limit reached. Please retry in ${rl.retryAfter} seconds.` },
      { status: 429, headers: { ...HEADERS, "Retry-After": String(rl.retryAfter) } },
    );
  }

  const loaded = loadActiveVerifiedModel();
  if (!loaded.ok) {
    return NextResponse.json({ detail: loaded.error }, { status: 503, headers: HEADERS });
  }

  let body: ScenarioPayload;
  try {
    const raw = await request.text();
    if (raw.length > MAX_BODY_BYTES) {
      return NextResponse.json(
        { detail: "Request body too large." },
        { status: 413, headers: HEADERS },
      );
    }
    body = JSON.parse(raw) as ScenarioPayload;
  } catch {
    return NextResponse.json({ detail: "Invalid JSON payload." }, { status: 400, headers: HEADERS });
  }

  const feature = body?.change?.feature;
  const newValue = body?.change?.new_value;
  if (typeof feature !== "string" || typeof newValue !== "number") {
    return NextResponse.json(
      { detail: "Provide change.feature (string) and change.new_value (number)." },
      { status: 422, headers: HEADERS },
    );
  }

  const outcome = runScenarioCheck(loaded.model, feature, newValue, body.base_features);
  if (!outcome.ok) {
    return NextResponse.json({ detail: outcome.error }, { status: 422, headers: HEADERS });
  }

  return NextResponse.json(outcome.result, { status: 200, headers: HEADERS });
}
