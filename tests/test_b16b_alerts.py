"""B16b privacy-first release alert contract tests (FIXTURE, NOT DATA @example.invalid emails only)."""

from __future__ import annotations

import pytest

from service.alerts import (
    InMemoryAlertStore,
    format_release_alert_message,
    mask_email_for_log,
)


def test_subscribe_requires_consent_and_valid_email() -> None:
    store = InMemoryAlertStore()
    with pytest.raises(ValueError, match="consent"):
        store.subscribe(email="FIXTURE_NOT_DATA@example.invalid", consent_confirmed=False)
    with pytest.raises(ValueError, match="valid email"):
        store.subscribe(email="not-an-email", consent_confirmed=True)
    assert store.count() == 0


def test_unsubscribe_deletes_record_immediately() -> None:
    store = InMemoryAlertStore()
    sub, raw_token = store.subscribe(
        email="FIXTURE_NOT_DATA@example.invalid",
        consent_confirmed=True,
    )
    assert store.count() == 1

    # Wrong token refused
    assert store.unsubscribe(subscription_id=sub.subscription_id, raw_token="bad-token") is False
    assert store.count() == 1

    # Valid token deletes immediately
    assert store.unsubscribe(subscription_id=sub.subscription_id, raw_token=raw_token) is True
    assert store.count() == 0


def test_alert_message_wording_and_masking() -> None:
    msg = format_release_alert_message(
        release_version="v0.2.0-level0-provisional",
        latest_month="2025-12",
        freshness_label="Updated monthly (scheduled)",
        release_url="https://example.invalid/map",
        unsubscribe_url="https://example.invalid/unsub",
    )
    assert "v0.2.0-level0-provisional" in msg
    assert "Updated monthly (scheduled)" in msg
    assert "live map" not in msg.lower()
    assert "safe beach" not in msg.lower()
    assert mask_email_for_log("FIXTURE_NOT_DATA@example.invalid") == "F***@example.invalid"
