"""B17 repository-wide secret scanner (AGENT.md Section 3 Rule 7, DEC-020).

Scans tracked/source text files (excluding .venv, node_modules, .next, out, .git, binary files)
for common API keys, tokens, and private key blocks. Never prints matched secret text.
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("google_api_key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("groq_api_key", re.compile(r"gsk_[0-9A-Za-z]{20,}")),
    ("huggingface_token", re.compile(r"hf_[0-9A-Za-z]{25,}")),
    ("github_pat", re.compile(r"(ghp_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,})")),
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key_block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    ".next",
    "out",
    "__pycache__",
    ".pytest_cache",
    "test-results",
    "playwright-report",
}

SCAN_SUFFIXES = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".mjs",
    ".json",
    ".geojson",
    ".yml",
    ".yaml",
    ".md",
    ".css",
    ".toml",
    ".cff",
    ".txt",
}


def scan_text(text: str, *, filename: str = "<text>") -> list[str]:
    """Return finding labels (never echoing the secret value itself!)."""
    findings: list[str] = []
    for label, pattern in SECRET_PATTERNS:
        if pattern.search(text):
            findings.append(f"{filename}: potential '{label}' pattern detected")
    return findings


def scan_repo(repo_root: Path) -> list[str]:
    findings: list[str] = []
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = set(path.relative_to(repo_root).parts)
        if rel_parts & SKIP_DIRS:
            continue
        if path.suffix.lower() not in SCAN_SUFFIXES and path.name != "Dockerfile":
            continue
        # Skip test files only? No — scan tests too (synthetic dummy patterns in tests are short/split).
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        findings.extend(scan_text(text, filename=str(path.relative_to(repo_root))))
    return findings


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    findings = scan_repo(repo_root)
    if findings:
        for f in findings:
            print(f"ERROR: {f}", file=sys.stderr)
        return 1
    print("Secret scan passed: 0 potential secrets detected across repository")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
