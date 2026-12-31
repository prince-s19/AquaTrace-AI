"""Grounded chat orchestrator: policy -> retrieve -> Gemini -> Groq fallback -> verified record fallback."""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from typing import Any

from chat.llm_clients import GeminiRestProvider, GroqRestProvider, LLMProvider
from chat.policy import ChatRateLimiter, evaluate_policy, sanitize_question
from chat.prompts import build_grounded_prompt
from chat.retriever import KnowledgeRetriever, RetrievalContext
from chat.verifier import verify_answer


@dataclass
class ChatResponse:
    status: str  # "answered" | "refused" | "not_found" | "rate_limited" | "invalid"
    answer: str
    provider_used: str  # "policy" | "gemini" | "groq" | "deterministic_fallback" | "none"
    fallback_used: bool
    retry_count: int
    is_stale: bool
    release_version: str
    verification_errors: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    refusal_category: str | None = None
    retry_after_seconds: int = 0
    cached: bool = False


def build_deterministic_record_answer(context: RetrievalContext, *, note: str | None = None) -> str:
    """Format the verified retrieved record directly (guarantees 0% numeric error)."""
    prefix = ""
    if context.is_stale:
        prefix = (
            f"Archive/stale data notice ({context.age_days} days since end of {context.latest_month}; "
            f"release {context.release_version}): "
        )
    header = f"{prefix}{note} " if note else prefix
    body = " ".join(context.passages)
    return (header + body).strip()


class GroundedChatService:
    """Orchestrates grounded QA with Gemini primary, Groq fallback, and hard numeric verification."""

    def __init__(
        self,
        *,
        retriever: KnowledgeRetriever | None = None,
        providers: list[LLMProvider] | None = None,
        rate_limiter: ChatRateLimiter | None = None,
        enable_cache: bool = True,
    ) -> None:
        self.retriever = retriever or KnowledgeRetriever()
        cfg = self.retriever.chat_cfg
        self.max_chars = int(cfg["max_question_chars"])
        self.max_regen = int(cfg["max_regen_attempts"])
        self.timeout_s = int(cfg["llm_timeout_seconds"])
        self.verified_citation_labels = [c["label"] for c in cfg["verified_citations"]]

        self.providers: list[LLMProvider] = (
            providers
            if providers is not None
            else [GeminiRestProvider(), GroqRestProvider()]
        )
        self.rate_limiter = rate_limiter or ChatRateLimiter(
            per_minute=int(cfg["rate_limit_per_min"]),
            daily_cap=int(cfg["daily_cap_per_client"]),
        )
        self.enable_cache = enable_cache
        self._cache: dict[str, ChatResponse] = {}

    def answer_question(
        self,
        raw_question: str,
        *,
        client_key: str = "anonymous",
        reference_date_iso: str | None = None,
    ) -> ChatResponse:
        # 1. Input validation
        try:
            question = sanitize_question(raw_question, max_chars=self.max_chars)
        except ValueError as exc:
            return ChatResponse(
                status="invalid",
                answer=str(exc),
                provider_used="none",
                fallback_used=False,
                retry_count=0,
                is_stale=False,
                release_version=self.retriever.results_doc["release_version"],
            )

        # 2. Abuse rate/daily cap guard
        allowed, limit_reason, retry_after = self.rate_limiter.allow(client_key)
        if not allowed:
            return ChatResponse(
                status="rate_limited",
                answer=f"{limit_reason} Please wait {retry_after} seconds before asking again.",
                provider_used="none",
                fallback_used=False,
                retry_count=0,
                is_stale=False,
                release_version=self.retriever.results_doc["release_version"],
                retry_after_seconds=retry_after,
            )

        # 3. Repeated-question cache (keyed by question hash + reference date)
        cache_key = hashlib.sha256(
            f"{question.lower()}|{reference_date_iso or 'now'}".encode("utf-8")
        ).hexdigest()
        if self.enable_cache and cache_key in self._cache:
            cached = self._cache[cache_key]
            return ChatResponse(**{**cached.__dict__, "cached": True})

        # 4. Deterministic refusal policy (before any LLM call!)
        decision = evaluate_policy(question)
        if decision.action == "refuse":
            resp = ChatResponse(
                status="refused",
                answer=decision.reason or "I cannot answer that question.",
                provider_used="policy",
                fallback_used=False,
                retry_count=0,
                is_stale=False,
                release_version=self.retriever.results_doc["release_version"],
                refusal_category=decision.category,
            )
            if self.enable_cache:
                self._cache[cache_key] = resp
            return resp

        # 5. Deterministic retrieval from real release data
        context = self.retriever.retrieve(question, reference_date_iso=reference_date_iso)
        if context.status == "not_found":
            resp = ChatResponse(
                status="not_found",
                answer=context.not_found_reason or "No matching record found in the active release.",
                provider_used="deterministic_fallback",
                fallback_used=False,
                retry_count=0,
                is_stale=context.is_stale,
                release_version=context.release_version,
            )
            if self.enable_cache:
                self._cache[cache_key] = resp
            return resp

        # 6. Provider chain: Gemini -> Groq fallback -> deterministic record fallback
        total_retries = 0
        all_verification_errors: list[str] = []

        for provider in self.providers:
            if not provider.is_configured():
                continue
            retry_reason: str | None = None
            for attempt in range(self.max_regen + 1):
                if attempt > 0:
                    total_retries += 1
                system_prompt, user_prompt = build_grounded_prompt(
                    question, context, retry_reason=retry_reason
                )
                try:
                    raw_answer = provider.generate(
                        system_prompt, user_prompt, timeout=self.timeout_s
                    )
                except Exception as exc:
                    all_verification_errors.append(f"{provider.name} unavailable: {type(exc).__name__}")
                    break  # Move immediately to next fallback provider (e.g. Groq)

                check = verify_answer(raw_answer, context)
                if check.ok:
                    resp = ChatResponse(
                        status="answered",
                        answer=raw_answer,
                        provider_used=provider.name,
                        fallback_used=(provider.name != "gemini"),
                        retry_count=total_retries,
                        is_stale=context.is_stale,
                        release_version=context.release_version,
                        verification_errors=all_verification_errors,
                        citations=(
                            self.verified_citation_labels
                            if context.topic == "citations"
                            else [f"release/results.json ({context.release_version})"]
                        ),
                    )
                    if self.enable_cache:
                        self._cache[cache_key] = resp
                    return resp

                all_verification_errors.extend(check.errors)
                retry_reason = "; ".join(check.errors)

        # 7. Deterministic verified record fallback (guarantees 0% numeric error!)
        fallback_answer = build_deterministic_record_answer(
            context,
            note="Showing the verified record directly.",
        )
        resp = ChatResponse(
            status="answered",
            answer=fallback_answer,
            provider_used="deterministic_fallback",
            fallback_used=True,
            retry_count=total_retries,
            is_stale=context.is_stale,
            release_version=context.release_version,
            verification_errors=all_verification_errors,
            citations=(
                self.verified_citation_labels
                if context.topic == "citations"
                else [f"release/results.json ({context.release_version})"]
            ),
        )
        if self.enable_cache:
            self._cache[cache_key] = resp
        return resp
