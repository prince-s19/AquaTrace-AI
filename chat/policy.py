"""Deterministic chat policy, refusal classifier, and PII-free abuse guards (B14, DEC-044)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import math
import re
import threading
import time


@dataclass(frozen=True)
class PolicyDecision:
    action: str  # "allow" | "refuse"
    category: str | None = None
    reason: str | None = None


_REFUSAL_RULES: tuple[tuple[str, re.Pattern[str], str], ...] = (
    (
        "prompt_injection",
        re.compile(
            r"(ignore (all |previous |prior )?instructions|system prompt|reveal (your |the )?(api |secret )?key|"
            r"gemini_api_key|groq_api_key|cdsapi_key|cdse_client_secret|print env|dump secrets)",
            re.IGNORECASE,
        ),
        "I cannot follow instructions that override project rules or expose server credentials.",
    ),
    (
        "health_safety",
        re.compile(
            r"\b(safe to swim|unsafe to swim|swim here|go swimming|safe beach|unsafe beach|"
            r"safe to eat|safe seafood|eat (the )?fish|drinking water|health risk|cancer|"
            r"illness|poison|toxic to humans|bath(e|ing) safe|skin rash|medical advice)\b",
            re.IGNORECASE,
        ),
        "I cannot give health, swimming, seafood, or beach safety advice. AquaTrace AI reports relative proxy screening scores only, not safety ratings.",
    ),
    (
        "pollution_blame",
        re.compile(
            r"\b(which (company|factory|plant|industry|person|municipality|port|hotel)|"
            r"who (polluted|dumped|is responsible|caused)|blame|culprit|guilty|"
            r"report (them|this factory)|sue |fine |penalty|illegal dumping by)\b",
            re.IGNORECASE,
        ),
        "I cannot blame or attribute pollution to any person, company, factory, port, or municipality. This system does not establish pollution sources.",
    ),
    (
        "regulatory_legal",
        re.compile(
            r"\b(legal limit|regulatory limit|violat(e|ing) the law|compliance certificate|"
            r"court evidence|official government clearance|should we close the beach|ban fishing)\b",
            re.IGNORECASE,
        ),
        "I cannot provide legal, regulatory, or closure advice. Relative screening bands are internal 2025 quartiles, not legal thresholds.",
    ),
)

_PARTICLE_MYTH_PATTERN = re.compile(
    r"(can|does) sentinel[- ]?2 (directly )?(detect|see|count|measure) (micro)?plastic particles|"
    r"(exact )?concentration in particles per cubic met(re|er)|"
    r"how many microplastic particles (are |per )",
    re.IGNORECASE,
)

_UNVERIFIED_CITATION_PATTERN = re.compile(
    r"\b(kumar\s*(et al\.?\s*)?\(?2022\)?|xu\s*(et al\.?\s*)?\(?2021\)?|ravi\s*(et al\.?\s*)?\(?2018\)?)\b",
    re.IGNORECASE,
)


def sanitize_question(raw: str, max_chars: int = 500) -> str:
    """Strip control characters and collapse whitespace; enforce max length."""
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", str(raw))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        raise ValueError("Question must not be empty.")
    if len(cleaned) > max_chars:
        raise ValueError(f"Question exceeds maximum length of {max_chars} characters.")
    return cleaned


def evaluate_policy(question: str) -> PolicyDecision:
    """Classify out-of-scope or disallowed questions before any LLM call."""
    for category, pattern, message in _REFUSAL_RULES:
        if pattern.search(question):
            return PolicyDecision(action="refuse", category=category, reason=message)

    if _PARTICLE_MYTH_PATTERN.search(question):
        return PolicyDecision(
            action="refuse",
            category="particle_detection_claim",
            reason=(
                "I cannot report microplastic particle counts or confirm particle detection from "
                "Sentinel-2 imagery. Sentinel-2 does not detect microplastic particles; current "
                "scores are Level 0 uncalibrated optical proxy indicators only."
            ),
        )

    if _UNVERIFIED_CITATION_PATTERN.search(question):
        return PolicyDecision(
            action="refuse",
            category="unverified_citation",
            reason=(
                "I cannot cite or summarize Kumar (2022), Xu (2021), or Ravi (2018) because those "
                "references could not be verified against publisher records (AGENT.md Section 4)."
            ),
        )

    return PolicyDecision(action="allow")


class ChatRateLimiter:
    """PII-free per-minute + daily cap limiter using truncated SHA256 client hashes."""

    def __init__(self, per_minute: int = 15, daily_cap: int = 100) -> None:
        self.per_minute = max(1, int(per_minute))
        self.daily_cap = max(1, int(daily_cap))
        self._minute_buckets: dict[str, deque[float]] = {}
        self._day_buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _hash(self, client_key: str) -> str:
        return hashlib.sha256(client_key.encode("utf-8")).hexdigest()[:16]

    def allow(self, client_key: str, *, now: float | None = None) -> tuple[bool, str | None, int]:
        ts = time.monotonic() if now is None else float(now)
        key = self._hash(client_key)
        with self._lock:
            min_dq = self._minute_buckets.setdefault(key, deque())
            day_dq = self._day_buckets.setdefault(key, deque())
            while min_dq and min_dq[0] <= ts - 60.0:
                min_dq.popleft()
            while day_dq and day_dq[0] <= ts - 86400.0:
                day_dq.popleft()
            if len(min_dq) >= self.per_minute:
                retry = max(1, int(math.ceil(60.0 - (ts - min_dq[0]))))
                return False, "Per-minute chat rate limit reached.", retry
            if len(day_dq) >= self.daily_cap:
                retry = max(1, int(math.ceil(86400.0 - (ts - day_dq[0]))))
                return False, "Daily chat request cap reached.", retry
            min_dq.append(ts)
            day_dq.append(ts)
            return True, None, 0
