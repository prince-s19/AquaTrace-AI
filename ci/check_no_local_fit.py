"""DEC-013 CI Check 1: forbid model fitting outside marked Google Colab entry points.

Scans pipeline/, models/, and service/ ASTs for training/fitting calls:
  .fit(), .fit_transform(), .fit_predict(), xgb.train(), GridSearchCV(),
  RandomizedSearchCV(), cross_validate(), cross_val_score().

The ONLY exempted files are .py files declaring at module level:
  AQUATRACE_COLAB_ENTRYPOINT = True
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys

FORBIDDEN_METHOD_CALLS = {"fit", "fit_transform", "fit_predict"}
FORBIDDEN_FUNC_CALLS = {
    "GridSearchCV",
    "RandomizedSearchCV",
    "cross_validate",
    "cross_val_score",
}
SCAN_DIRS = ("pipeline", "models", "service")


def _is_marked_colab_entrypoint(tree: ast.Module) -> bool:
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id == "AQUATRACE_COLAB_ENTRYPOINT"
                    and isinstance(stmt.value, ast.Constant)
                    and stmt.value.value is True
                ):
                    return True
    return False


def check_source_text(source: str, *, filename: str = "<source>") -> list[str]:
    """Return DEC-013 violations for a single Python source string."""
    tree = ast.parse(source, filename=filename)
    if _is_marked_colab_entrypoint(tree):
        return []

    errors: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute):
            if node.func.attr in FORBIDDEN_METHOD_CALLS:
                errors.append(
                    f"{filename}:{node.lineno}: forbidden fitting call '.{node.func.attr}()' outside Colab entry point (DEC-013)"
                )
            elif node.func.attr == "train" and isinstance(node.func.value, ast.Name) and node.func.value.id in {"xgb", "xgboost"}:
                errors.append(
                    f"{filename}:{node.lineno}: forbidden fitting call '{node.func.value.id}.train()' outside Colab entry point (DEC-013)"
                )
        elif isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_FUNC_CALLS:
            errors.append(
                f"{filename}:{node.lineno}: forbidden CV/tuning fit call '{node.func.id}()' outside Colab entry point (DEC-013)"
            )
    return errors


def check_repo(repo_root: Path) -> list[str]:
    errors: list[str] = []
    for dirname in SCAN_DIRS:
        target = repo_root / dirname
        if not target.is_dir():
            continue
        for py_file in sorted(target.rglob("*.py")):
            errors.extend(
                check_source_text(py_file.read_text(encoding="utf-8"), filename=str(py_file))
            )
    return errors


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    errors = check_repo(repo_root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("DEC-013 Colab-only fitting guard passed: 0 violations outside marked Colab entry point")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
