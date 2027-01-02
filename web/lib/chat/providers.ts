export interface LLMProvider {
  name: "gemini" | "groq";
  isConfigured(): boolean;
  generate(systemPrompt: string, userPrompt: string, timeoutMs?: number): Promise<string>;
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal, cache: "no-store" });
  } finally {
    clearTimeout(timer);
  }
}

export class GeminiProvider implements LLMProvider {
  readonly name = "gemini" as const;

  isConfigured(): boolean {
    return Boolean(process.env.GEMINI_API_KEY?.trim() && process.env.GEMINI_MODEL?.trim());
  }

  async generate(systemPrompt: string, userPrompt: string, timeoutMs = 15_000): Promise<string> {
    const apiKey = process.env.GEMINI_API_KEY?.trim();
    const model = process.env.GEMINI_MODEL?.trim();
    if (!apiKey || !model) {
      throw new Error("Gemini provider requires GEMINI_API_KEY and GEMINI_MODEL.");
    }

    const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`;
    const res = await fetchWithTimeout(
      url,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-goog-api-key": apiKey,
        },
        // Strictly NO tools / NO Google Search grounding — local verified context only.
        body: JSON.stringify({
          system_instruction: { parts: [{ text: systemPrompt }] },
          contents: [{ role: "user", parts: [{ text: userPrompt }] }],
          generationConfig: {
            temperature: 0.0,
            maxOutputTokens: 450,
          },
        }),
      },
      timeoutMs,
    );

    if (!res.ok) {
      throw new Error(`Gemini HTTP ${res.status}`);
    }
    const body = (await res.json()) as {
      candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
    };
    const text = (body.candidates?.[0]?.content?.parts ?? [])
      .map((p) => p.text ?? "")
      .join("")
      .trim();
    if (!text) throw new Error("Gemini returned empty text.");
    return text;
  }
}

export class GroqProvider implements LLMProvider {
  readonly name = "groq" as const;

  isConfigured(): boolean {
    return Boolean(process.env.GROQ_API_KEY?.trim() && process.env.GROQ_MODEL?.trim());
  }

  async generate(systemPrompt: string, userPrompt: string, timeoutMs = 15_000): Promise<string> {
    const apiKey = process.env.GROQ_API_KEY?.trim();
    const model = process.env.GROQ_MODEL?.trim();
    if (!apiKey || !model) {
      throw new Error("Groq provider requires GROQ_API_KEY and GROQ_MODEL.");
    }

    const res = await fetchWithTimeout(
      "https://api.groq.com/openai/v1/chat/completions",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${apiKey}`,
        },
        body: JSON.stringify({
          model,
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: userPrompt },
          ],
          temperature: 0.0,
          max_tokens: 900,
        }),
      },
      timeoutMs,
    );

    if (!res.ok) {
      throw new Error(`Groq HTTP ${res.status}`);
    }
    const body = (await res.json()) as {
      choices?: Array<{ message?: { content?: string } }>;
    };
    const text = String(body.choices?.[0]?.message?.content ?? "").trim();
    if (!text) throw new Error("Groq returned empty text.");
    return text;
  }
}
