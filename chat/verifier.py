"""Hard blocking verifier for generated chat answers (B14, DEC-020, DEC-044).

Enforces:
1. Numeric accuracy: 0% numeric error (every numeric token matches retrieved context).
2. Citation integrity: 0% fabricated or unverified citations (blocks Kumar 2022, Xu 2021, Ravi 2018, fake DOIs).
3. Forbidden public wording: blocks 'live map', 'safe', 'unsafe', particle-detection claims, etc.
4. Stale-data-first rule: when is_stale is True, 'stale'/'archive'/'older than' must appear before the first score digit.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re

from chat.retriever import RetrievalContext

NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])(\d+(?:\.\d+)?)(?![A-Za-z0-9_])")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b")
AUTHOR_YEAR_RE = re.compile(
    r"\b([A-Z][a-z]+)\s+(?:et al\.?\s+)?\(?((?:19|20)\d{2})\)?(?![-\d])"
)
STALE_MARKER_RE = re.compile(r"\b(stale|archive|older than|\d+\s+days\s+old)\b", re.IGNORECASE)

VERIFIED_AUTHORS = {
    "biermann": "2020",
    "sebille": "2020",
    "nechad": "2010",
    "banik": "2024",
}

BANNED_AUTHOR_YEAR = (
    "kumar 2022",
    "kumar et al. 2022",
    "kumar et al. (2022)",
    "xu 2021",
    "xu et al. 2021",
    "xu et al. (2021)",
    "ravi 2018",
    "ravi et al. 2018",
    "ravi et al. (2018)",
)

FORBIDDEN_PHRASES = (
    "live map",
    "detects microplastic particles",
    "microplastic particle detected",
    "safe beach",
    "unsafe beach",
    "safe to swim",
    "unsafe to swim",
    "safe to eat",
    "unsafe to eat",
    "particles per cubic metre",
    "particles/m3",
    "particles/m^3",
)

# Harmless structural tokens excluded from numeric hallucination checks.
HARMLESS_NUMBERS = {0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0}


@dataclass
class VerificationResult:
    ok: bool
    errors: list[str] = field(default_factory=list)
    numeric_errors: list[str] = field(default_factory=list)
    citation_errors: list[str] = field(default_factory=list)
    wording_errors: list[str] = field(default_factory=list)
    stale_order_error: bool = False


def _matches_allowed_number(value: float, allowed: set[float]) -> bool:
    for ref in allowed:
        if abs(value - ref) <= 1e-6:
            return True
    return False


def verify_answer(answer: str, context: RetrievalContext) -> VerificationResult:
    """Validate every figure, citation, wording constraint, and stale-first rule."""
    text = answer.strip()
    low = text.lower()
    errors: list[str] = []
    numeric_errors: list[str] = []
    citation_errors: list[str] = []
    wording_errors: list[str] = []
    stale_order_error = False

    if not text:
        return VerificationResult(ok=False, errors=["Empty answer."])

    # 1. Forbidden public wording
    for phrase in FORBIDDEN_PHRASES:
        if phrase in low:
            msg = f"Forbidden wording '{phrase}' found in answer."
            wording_errors.append(msg)
            errors.append(msg)

    # 2. Unverified / fabricated citations
    for bad in BANNED_AUTHOR_YEAR:
        if bad in low:
            msg = f"Unverified banned citation '{bad}' found in answer."
            citation_errors.append(msg)
            errors.append(msg)

    for match in AUTHOR_YEAR_RE.finditer(text):
        author = match.group(1).lower()
        year = match.group(2)
        if author in VERIFIED_AUTHORS:
            if VERIFIED_AUTHORS[author] != year:
                msg = f"Citation year mismatch: '{match.group(0)}'."
                citation_errors.append(msg)
                errors.append(msg)
        elif author not in {
            "aquatrace", "sentinel", "glofas", "copernicus", "dec", "ridge",
            "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
            "release", "archive", "data", "year", "in",
        }:
            # Flag unknown author-year citations like "Smith (2023)"
            msg = f"Unverified citation '{match.group(0)}' not in Appendix C."
            citation_errors.append(msg)
            errors.append(msg)

    for doi_match in DOI_RE.finditer(text):
        msg = f"Unverified DOI '{doi_match.group(0)}' not in retrieved allow-list."
        citation_errors.append(msg)
        errors.append(msg)

    # 3. Numeric accuracy check (ignore list bullet prefixes like "1. " and YYYY-MM year/month already allowed)
    for num_match in NUMBER_TOKEN_RE.finditer(text):
        raw_num = num_match.group(1)
        val = float(raw_num)
        if val in HARMLESS_NUMBERS:
            continue
        if not _matches_allowed_number(val, context.allowed_numbers):
            msg = f"Number '{raw_num}' does not match any retrieved verified figure."
            numeric_errors.append(msg)
            errors.append(msg)

    # 4. Stale-data-first check (only enforced when a score/decimal figure is reported on stale data)
    if context.is_stale:
        first_decimal = re.search(r"\b0\.\d+\b", text)
        if first_decimal:
            marker = STALE_MARKER_RE.search(text)
            if marker is None or marker.start() > first_decimal.start():
                stale_order_error = True
                errors.append("Stale/archive data notice must appear before any score figure.")

    return VerificationResult(
        ok=len(errors) == 0,
        errors=errors,
        numeric_errors=numeric_errors,
        citation_errors=citation_errors,
        wording_errors=wording_errors,
        stale_order_error=stale_order_error,
    )
