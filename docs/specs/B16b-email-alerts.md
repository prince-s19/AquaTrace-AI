# B16b Specification — Opt-In Release Alert Contract (No Accounts)

- **Status**: **Implemented & verified locally (`3/3` pytest pass; zero real emails stored)** (`2026-12-31`, `DEC-046`)
- **Build item**: B16b (`AGENT.md` Section 11; Blueprint v2.0 Sections 15, 19, and 20)
- **Date drafted**: `2026-12-31`
- **Owner**: Prince S (temporary — all roles, `DEC-008`)

---

## 1. Goal

Define and unit-test a minimal, **privacy-first opt-in release-alert contract** in `service/alerts.py` (no user accounts, no passwords, no tracking pixels, emails kept **only** for sending release notices and deleted immediately on unsubscribe).

## 2. Rules (`AGENT.md` Section 11)

- Zero personal emails committed to Git, logs, or test outputs (`tests/` uses `@example.invalid` `FIXTURE, NOT DATA` addresses only).
- Requires explicit double-opt-in consent flag (`consent_confirmed: true`) and one-click unsubscribe token deletion.
- Alert messages follow exact `AGENT.md` Section 2 wording (`"Updated monthly (scheduled)"`, no `"live"`, no `"safe"`/`"unsafe"`, no particle-detection claims).

## 3. Outputs (when approved)

- `service/alerts.py` — pure-stdlib subscription validator, SHA256-hashed unsubscribe token generator, in-memory store interface (pluggable when hosting SMTP/Resend secrets are added), and plain-text release alert formatter.
- `tests/test_b16b_alerts.py` — tests consent enforcement, invalid email rejection, immediate deletion on unsubscribe, and forbidden-wording guard (`FIXTURE, NOT DATA` `@example.invalid` only).

## 4. Acceptance Test

1. Rejects subscription without explicit consent or with malformed email.
2. Unsubscribe immediately deletes the record (`count == 0` afterward).
3. Formatted alert text contains release version, date, freshness label, and zero forbidden wording.
4. Zero real SMTP keys or third-party email SDKs required in CI.

## 5. Out of Scope

- Live SMTP/email provider account setup (deferred to optional post-hosting enhancement).
- User account login or profile storage (`AGENT.md` Section 11).
