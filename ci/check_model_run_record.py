"""DEC-013 CI Check 2: validate model artefact run records under models/ and release/.

Every run_record.json / *.model.json must name:
- model_version (non-empty string)
- colab_session (non-empty string)
- git_commit_hash (40-char lowercase hex SHA)
- data_window (object with start_date and end_date)
- random_seed (integer)
- input_file_checksums (non-empty dict of path -> 64-char SHA256 hex)
- library_versions (object containing python, scikit-learn, xgboost, pandas, numpy)
- leakage_audit_status == "PASS"
"""

from __future__ import annotations

import json
import re
from pathlib import Path
import sys
from typing import Any

HEX_40 = re.compile(r"^[0-9a-f]{40}$")
HEX_64 = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_LIBS = ("python", "numpy", "pandas", "scikit-learn", "xgboost")


def validate_run_record(record: dict[str, Any], *, source_name: str = "<record>") -> list[str]:
    errors: list[str] = []
    if not isinstance(record, dict):
        return [f"{source_name}: run record must be a JSON object"]

    for field in ("model_version", "colab_session"):
        val = record.get(field)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{source_name}: missing or empty '{field}'")

    commit = record.get("git_commit_hash")
    if not isinstance(commit, str) or not HEX_40.match(commit):
        errors.append(f"{source_name}: 'git_commit_hash' must be a full 40-char hex SHA")

    window = record.get("data_window")
    if (
        not isinstance(window, dict)
        or not isinstance(window.get("start_date"), str)
        or not window["start_date"].strip()
        or not isinstance(window.get("end_date"), str)
        or not window["end_date"].strip()
    ):
        errors.append(f"{source_name}: 'data_window' must contain non-empty start_date and end_date")

    seed = record.get("random_seed")
    if isinstance(seed, bool) or not isinstance(seed, int):
        errors.append(f"{source_name}: 'random_seed' must be an integer")

    checksums = record.get("input_file_checksums")
    if not isinstance(checksums, dict) or not checksums:
        errors.append(f"{source_name}: 'input_file_checksums' must be a non-empty dict (DEC-018)")
    else:
        for k, sha in checksums.items():
            if not isinstance(sha, str) or not HEX_64.match(sha):
                errors.append(f"{source_name}: checksum for '{k}' is not a valid 64-char SHA256 hex")

    libs = record.get("library_versions")
    if not isinstance(libs, dict):
        errors.append(f"{source_name}: missing 'library_versions' object")
    else:
        for lib in REQUIRED_LIBS:
            if not isinstance(libs.get(lib), str) or not libs[lib].strip():
                errors.append(f"{source_name}: missing library version for '{lib}'")

    if record.get("leakage_audit_status") != "PASS":
        errors.append(f"{source_name}: 'leakage_audit_status' must be 'PASS'")

    return errors


def check_repo(repo_root: Path) -> tuple[int, list[str]]:
    errors: list[str] = []
    candidates: list[Path] = []
    for dirname in ("models", "release"):
        target = repo_root / dirname
        if not target.is_dir():
            continue
        candidates.extend(sorted(target.rglob("run_record.json")))
        candidates.extend(sorted(target.rglob("*.model.json")))
    for path in candidates:
        data = json.loads(path.read_text(encoding="utf-8"))
        errors.extend(validate_run_record(data, source_name=str(path)))
    return len(candidates), errors


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    count, errors = check_repo(repo_root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    if count == 0:
        print("DEC-013 run-record check passed: 0 model run records present yet (awaiting H7 Colab run)")
    else:
        print(f"DEC-013 run-record check passed: {count} valid model run record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
