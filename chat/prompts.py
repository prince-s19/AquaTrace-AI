"""Grounded prompt builder for Gemini / Groq chat generation (B14, DEC-044)."""

from __future__ import annotations

from chat.retriever import RetrievalContext


def build_grounded_prompt(
    question: str,
    context: RetrievalContext,
    *,
    retry_reason: str | None = None,
) -> tuple[str, str]:
    """Return (system_instruction, user_prompt) strictly grounded in retrieved context."""
    stale_rule = (
        f"CRITICAL: This dataset is an archive/stale snapshot ({context.age_days} days since "
        f"the end of {context.latest_month}). You MUST explicitly state that the data is stale/archive "
        "BEFORE giving any numeric score or figure."
        if context.is_stale
        else "State the exact snapshot date (YYYY-MM) for every score you report."
    )
    system = (
        "You are AquaTrace AI's grounded coastal information assistant. Follow every rule:\n"
        "1. Answer ONLY from the provided verified context. Do not invent numbers, dates, or citations.\n"
        "2. Never claim Sentinel-2 detects microplastic particles or gives concentrations without field calibration.\n"
        "3. Never use the words 'live map', 'safe', 'unsafe', 'safe to swim', or 'safe to eat'.\n"
        "4. Describe Grade C or wide intervals as uncertain.\n"
        f"5. {stale_rule}\n"
        "6. Keep answers plain, concise, and factual. No marketing language."
    )
    joined_passages = "\n".join(f"- {p}" for p in context.passages)
    retry_note = f"\nPREVIOUS ATTEMPT REJECTED: {retry_reason}. Fix strictly.\n" if retry_reason else ""
    user = (
        f"Verified release: {context.release_version} (latest composite {context.latest_month}).\n"
        f"Verified context:\n{joined_passages}\n"
        f"{retry_note}\n"
        f"User question: {question}"
    )
    return system, user
