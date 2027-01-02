import { NextRequest, NextResponse } from "next/server";
import { loadGroundingData } from "@/lib/chat/retriever";
import { handleChatQuestion } from "@/lib/chat/service";
import type { ChatApiRequest } from "@/lib/chat/types";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const MAX_BODY_BYTES = 8192;
const HEADERS = {
  "Cache-Control": "no-store",
  "X-Content-Type-Options": "nosniff",
};

export async function GET() {
  const data = loadGroundingData();
  return NextResponse.json(
    {
      assistant: "Aqua AI",
      grounding: "strict_local_release_only",
      releaseVersion: data.resultsDoc.release_version,
      latestMonth: data.latestMonth,
      providersConfigured: {
        gemini: Boolean(process.env.GEMINI_API_KEY?.trim() && process.env.GEMINI_MODEL?.trim()),
        groq: Boolean(process.env.GROQ_API_KEY?.trim() && process.env.GROQ_MODEL?.trim()),
        deterministicFallback: true,
      },
    },
    { status: 200, headers: HEADERS },
  );
}

export async function POST(request: NextRequest) {
  const contentLength = Number(request.headers.get("content-length") ?? "0");
  if (Number.isFinite(contentLength) && contentLength > MAX_BODY_BYTES) {
    return NextResponse.json(
      { error: "Request body too large." },
      { status: 413, headers: HEADERS },
    );
  }

  let body: ChatApiRequest;
  try {
    const raw = await request.text();
    if (raw.length > MAX_BODY_BYTES) {
      return NextResponse.json(
        { error: "Request body too large." },
        { status: 413, headers: HEADERS },
      );
    }
    body = JSON.parse(raw) as ChatApiRequest;
  } catch {
    return NextResponse.json(
      { error: "Invalid JSON payload." },
      { status: 400, headers: HEADERS },
    );
  }

  const forwarded = request.headers.get("x-forwarded-for") ?? "";
  const clientIp = forwarded.split(",")[0]?.trim() || request.headers.get("x-real-ip") || "local";

  const result = await handleChatQuestion(body?.question ?? "", {
    screen: body?.screen,
    locale: body?.locale,
    clientKey: clientIp,
  });

  const statusCode =
    result.status === "rate_limited" ? 429 : result.status === "invalid" ? 400 : 200;

  return NextResponse.json(result, {
    status: statusCode,
    headers:
      result.status === "rate_limited" && result.retryAfterSeconds
        ? { ...HEADERS, "Retry-After": String(result.retryAfterSeconds) }
        : HEADERS,
  });
}
