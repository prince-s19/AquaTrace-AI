"""Static AST guard enforcing DEC-018 in data-producing Python code (pipeline/).

Fails if any .py file under pipeline/ imports a random-number generator library
or embeds a hardcoded numeric array assigned to a data-like variable name.
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys

FORBIDDEN_IMPORTS = {"random", "secrets"}
FORBIDDEN_ATTR_PREFIXES = ("np.random", "numpy.random", "scipy.stats")
FORBIDDEN_CALL_NAMES = {"randn", "randint", "default_rng", "random_sample"}
DATA_VAR_KEYWORDS = (
    "ndvi",
    "ndwi",
    "turbidity",
    "discharge",
    "rainfall",
    "temperature",
    "wind",
    "risk_score",
    "satellite",
    "chlorophyll",
)


def _is_numeric_constant(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        return _is_numeric_constant(node.operand)
    return False


def check_source_text(source: str, *, filename: str = "<source>") -> list[str]:
    """Inspect Python source text and return a list of DEC-018 violations."""
    errors: list[str] = []
    tree = ast.parse(source, filename=filename)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in FORBIDDEN_IMPORTS or alias.name in FORBIDDEN_ATTR_PREFIXES:
                    errors.append(f"{filename}:{node.lineno}: forbidden RNG import '{alias.name}'")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            if root in FORBIDDEN_IMPORTS or node.module.startswith(FORBIDDEN_ATTR_PREFIXES):
                errors.append(f"{filename}:{node.lineno}: forbidden RNG import from '{node.module}'")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Attribute) and node.func.attr in FORBIDDEN_CALL_NAMES:
                errors.append(f"{filename}:{node.lineno}: forbidden RNG call '.{node.func.attr}()'")
            elif isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALL_NAMES:
                errors.append(f"{filename}:{node.lineno}: forbidden RNG call '{node.func.id}()'")
        elif isinstance(node, ast.Assign):
            if isinstance(node.value, (ast.List, ast.Tuple)) and len(node.value.elts) >= 4:
                if all(_is_numeric_constant(elt) for elt in node.value.elts):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and any(
                            kw in target.id.lower() for kw in DATA_VAR_KEYWORDS
                        ):
                            errors.append(
                                f"{filename}:{node.lineno}: hardcoded numeric array assigned to '{target.id}'"
                            )

    return errors


def check_directory(target_dir: Path) -> list[str]:
    """Scan all .py files under target_dir for DEC-018 violations."""
    errors: list[str] = []
    if not target_dir.is_dir():
        return errors
    for py_file in sorted(target_dir.rglob("*.py")):
        errors.extend(
            check_source_text(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        )
    return errors


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    errors: list[str] = []
    for dirname in ("pipeline", "service"):
        errors.extend(check_directory(repo_root / dirname))
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("RNG/hardcode guard passed: 0 violations in pipeline/ and service/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
