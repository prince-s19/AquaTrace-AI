"""B3 provenance, checksum, failure-record, and integrity verification helpers.

Stdlib only (Python 3.12). Enforces DEC-018 (real data only) and DEC-027:
- Every raw file in data/raw/ (except README.md) requires a matching provenance
  JSON record in release/provenance/ with all 9 required fields and matching SHA256.
- Credentials and tokens are redacted before any record is written.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any

REQUIRED_PROVENANCE_FIELDS: tuple[str, ...] = (
    "source_url",
    "retrieved_at_utc",
    "product_name",
    "product_version",
    "request_parameters",
    "licence_and_attribution",
    "sha256",
    "file_size_bytes",
    "downloader_commit_hash",
    "file_path",
)

_SENSITIVE_KEY_TOKENS = ("key", "token", "password", "secret", "auth", "credential")


class ProvenanceError(ValueError):
    """Raised when raw files lack valid matching provenance records."""


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format (trailing Z)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def compute_sha256(path: Path) -> str:
    """Compute lowercase hex SHA256 checksum of a file in streaming chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_git_commit_hash(repo_root: Path | None = None) -> str:
    """Return current Git HEAD commit hash, or raise RuntimeError if unavailable."""
    cmd = ["git", "rev-parse", "HEAD"]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(
            "Unable to determine downloader Git commit hash; run inside a Git repository."
        )
    return proc.stdout.strip()


def redact_params(params: dict[str, Any]) -> dict[str, Any]:
    """Recursively redact credential-like keys before writing logs or JSON records."""
    cleaned: dict[str, Any] = {}
    for key, val in params.items():
        if any(tok in str(key).lower() for tok in _SENSITIVE_KEY_TOKENS):
            cleaned[key] = "[REDACTED]"
        elif isinstance(val, dict):
            cleaned[key] = redact_params(val)
        else:
            cleaned[key] = val
    return cleaned


def _record_filename(request_id: str, suffix: str) -> str:
    safe = "".join(ch if ch.isalnum() or ch in ("-", "_", ".") else "_" for ch in request_id)
    return f"{safe}.{suffix}.json"


def write_provenance_record(
    provenance_dir: Path,
    *,
    request_id: str,
    source_url: str,
    product_name: str,
    product_version: str,
    request_parameters: dict[str, Any],
    licence_and_attribution: str,
    raw_file: Path,
    relative_file_path: str,
    downloader_commit_hash: str,
    retrieved_at_utc: str | None = None,
) -> Path:
    """Write a verified provenance JSON record for a completed download."""
    size = raw_file.stat().st_size
    if size <= 0:
        raise ProvenanceError(f"Refusing to record empty raw file: {relative_file_path}")

    record = {
        "status": "verified",
        "request_id": request_id,
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc or utc_now_iso(),
        "product_name": product_name,
        "product_version": product_version,
        "request_parameters": redact_params(request_parameters),
        "licence_and_attribution": licence_and_attribution,
        "sha256": compute_sha256(raw_file),
        "file_size_bytes": size,
        "downloader_commit_hash": downloader_commit_hash,
        "file_path": relative_file_path.replace("\\", "/"),
    }

    provenance_dir.mkdir(parents=True, exist_ok=True)
    out_path = provenance_dir / _record_filename(request_id, "provenance")
    out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return out_path


def write_failure_record(
    provenance_dir: Path,
    *,
    request_id: str,
    source_url: str,
    product_name: str,
    request_parameters: dict[str, Any],
    reason: str,
    deleted_partial_file: bool,
    downloader_commit_hash: str,
) -> Path:
    """Write a structured failure record when a download fails."""
    record = {
        "status": "failed",
        "request_id": request_id,
        "source_url": source_url,
        "retrieved_at_utc": utc_now_iso(),
        "product_name": product_name,
        "request_parameters": redact_params(request_parameters),
        "reason": reason,
        "deleted_partial_file": deleted_partial_file,
        "downloader_commit_hash": downloader_commit_hash,
    }
    provenance_dir.mkdir(parents=True, exist_ok=True)
    out_path = provenance_dir / _record_filename(request_id, "failure")
    out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return out_path


def write_missing_record(
    provenance_dir: Path,
    *,
    request_id: str,
    product_name: str,
    request_parameters: dict[str, Any],
    reason: str,
    downloader_commit_hash: str,
) -> Path:
    """Write a missing-data record when a provider/access legitimately lacks data."""
    record = {
        "status": "missing",
        "request_id": request_id,
        "recorded_at_utc": utc_now_iso(),
        "product_name": product_name,
        "request_parameters": redact_params(request_parameters),
        "reason": reason,
        "downloader_commit_hash": downloader_commit_hash,
    }
    provenance_dir.mkdir(parents=True, exist_ok=True)
    out_path = provenance_dir / _record_filename(request_id, "missing")
    out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return out_path


def verify_raw_provenance(raw_dir: Path, provenance_dir: Path) -> list[str]:
    """Verify every file under raw_dir (except README.md) has a matching record.

    Returns a list of error strings (empty when all checks pass).
    """
    errors: list[str] = []
    if not raw_dir.is_dir():
        return [f"Raw directory does not exist: {raw_dir}"]

    records_by_path: dict[str, dict[str, Any]] = {}
    if provenance_dir.is_dir():
        for rec_file in sorted(provenance_dir.glob("*.provenance.json")):
            try:
                rec = json.loads(rec_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                errors.append(f"{rec_file.name}: invalid JSON ({exc})")
                continue
            if rec.get("status") != "verified":
                errors.append(f"{rec_file.name}: expected status 'verified'")
                continue
            missing_fields = [f for f in REQUIRED_PROVENANCE_FIELDS if f not in rec or rec[f] in ("", None)]
            if missing_fields:
                errors.append(f"{rec_file.name}: missing required field(s): {missing_fields}")
                continue
            rel = str(rec["file_path"]).replace("\\", "/")
            records_by_path[rel] = rec

    raw_files = [
        p
        for p in sorted(raw_dir.rglob("*"))
        if p.is_file() and p.name != "README.md"
    ]

    for raw_file in raw_files:
        rel = raw_file.relative_to(raw_dir).as_posix()
        rec = records_by_path.get(rel)
        if rec is None:
            errors.append(f"{rel}: missing matching provenance record")
            continue

        actual_size = raw_file.stat().st_size
        if actual_size != rec["file_size_bytes"]:
            errors.append(
                f"{rel}: byte size mismatch (disk={actual_size}, record={rec['file_size_bytes']})"
            )

        actual_sha = compute_sha256(raw_file)
        if actual_sha != rec["sha256"]:
            errors.append(
                f"{rel}: SHA256 mismatch (disk={actual_sha}, record={rec['sha256']})"
            )

    return errors
