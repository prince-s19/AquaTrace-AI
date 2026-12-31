"""B16b privacy-first opt-in release-alert contract (pure stdlib, zero accounts, AGENT.md Section 11).

Rules:
- No user accounts or passwords.
- Explicit consent required (consent_confirmed=True).
- Emails stored strictly for release alerts; immediate deletion on unsubscribe.
- Zero real personal emails committed to Git, logs, or test outputs.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
import hashlib
import os
import re
from typing import Any

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
FORBIDDEN_ALERT_PHRASES = (
    "live map",
    "safe beach",
    "unsafe beach",
    "detects microplastic particles",
    "particles per cubic metre",
)


@dataclass(frozen=True)
class AlertSubscription:
    subscription_id: str
    email: str
    unsubscribe_token_sha256: str
    release_channel: str


class InMemoryAlertStore:
    """Minimal in-memory store interface (swappable for hosting provider when SMTP secrets are added)."""

    def __init__(self) -> None:
        self._records: dict[str, AlertSubscription] = {}

    def count(self) -> int:
        return len(self._records)

    def subscribe(
        self,
        *,
        email: str,
        consent_confirmed: bool,
        release_channel: str = "monthly_release",
    ) -> tuple[AlertSubscription, str]:
        if consent_confirmed is not True:
            raise ValueError("Explicit consent (consent_confirmed=True) is required to subscribe.")
        normalized = str(email).strip().lower()
        if not EMAIL_RE.match(normalized):
            raise ValueError("Please provide a valid email address.")
        sub_id = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
        raw_token = base64.urlsafe_b64encode(os.urandom(24)).rstrip(b"=").decode("ascii")
        token_sha = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        sub = AlertSubscription(
            subscription_id=sub_id,
            email=normalized,
            unsubscribe_token_sha256=token_sha,
            release_channel=release_channel,
        )
        self._records[sub_id] = sub
        return sub, raw_token

    def unsubscribe(self, *, subscription_id: str, raw_token: str) -> bool:
        sub = self._records.get(subscription_id)
        if sub is None:
            return False
        token_sha = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        if token_sha != sub.unsubscribe_token_sha256:
            return False
        # Immediate deletion per AGENT.md Section 11.
        del self._records[subscription_id]
        return True


def format_release_alert_message(
    *,
    release_version: str,
    latest_month: str,
    freshness_label: str,
    release_url: str,
    unsubscribe_url: str,
) -> str:
    """Build a plain-text release notification adhering strictly to AGENT.md Section 2."""
    msg = (
        f"AquaTrace AI: Ocean Edition — New Release ({release_version})\n\n"
        f"Schedule: {freshness_label}\n"
        f"Latest composite month: {latest_month}\n"
        f"View Coastal risk map: {release_url}\n\n"
        "Note: Scores are relative proxy screening indicators only. Sentinel-2 does not "
        "detect microplastic particles, and bands are not beach or seafood safety advice.\n\n"
        f"Unsubscribe and delete your email immediately: {unsubscribe_url}\n"
    )
    low = msg.lower()
    for banned in FORBIDDEN_ALERT_PHRASES:
        if banned in low:
            raise ValueError(f"Forbidden public wording '{banned}' in alert message.")
    return msg


def mask_email_for_log(email: str) -> str:
    """Never log raw personal emails."""
    local, _, domain = str(email).partition("@")
    if not domain:
        return "***"
    return f"{local[:1]}***@{domain}"
