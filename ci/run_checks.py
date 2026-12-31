"""Cross-platform CI runner invoked by .github/workflows/ci.yml (DEC-003).

Enforces the exact runtime pins from DEC-004 (Python 3.12) and DEC-005
(Node.js v26.15.1). Exits non-zero if either runtime is missing or mismatched.
"""

from pathlib import Path
import shutil
import subprocess
import sys

REQUIRED_PYTHON = (3, 12)
REQUIRED_NODE = "v26.15.1"
REPO_ROOT = Path(__file__).resolve().parent.parent


def check_runtimes() -> tuple[str, str]:
    py_actual = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    if (sys.version_info.major, sys.version_info.minor) != REQUIRED_PYTHON:
        print(
            f"ERROR: Python {REQUIRED_PYTHON[0]}.{REQUIRED_PYTHON[1]}.x is required "
            f"(found {py_actual}). Do not lower the pin (DEC-004).",
            file=sys.stderr,
        )
        raise SystemExit(2)

    node_bin = shutil.which("node")
    if not node_bin:
        print(
            f"ERROR: Node.js {REQUIRED_NODE} is required, but 'node' was not found on PATH (DEC-005).",
            file=sys.stderr,
        )
        raise SystemExit(2)

    node_actual = subprocess.check_output([node_bin, "--version"], text=True).strip()
    if node_actual != REQUIRED_NODE:
        print(
            f"ERROR: Node.js {REQUIRED_NODE} is required "
            f"(found {node_actual}). Do not lower the pin (DEC-005).",
            file=sys.stderr,
        )
        raise SystemExit(2)

    return py_actual, node_actual


def run_step(label: str, cmd: list[str]) -> int:
    print(f"=== {label}: {' '.join(cmd)} ===")
    result = subprocess.run(cmd, cwd=REPO_ROOT, check=False)
    print(f"=== {label} exit code: {result.returncode} ===")
    return result.returncode


def main() -> int:
    py_actual, node_actual = check_runtimes()
    print(f"Runtime check passed: Python {py_actual}, Node.js {node_actual}")

    npm_bin = shutil.which("npm")
    if not npm_bin:
        print("ERROR: 'npm' was not found on PATH.", file=sys.stderr)
        return 2

    rc_rng = run_step("rng guard", [sys.executable, "ci/check_no_rng.py"])
    rc_fit = run_step("colab-only fit guard", [sys.executable, "ci/check_no_local_fit.py"])
    rc_rec = run_step("model run-record check", [sys.executable, "ci/check_model_run_record.py"])
    rc_sec = run_step("secret scan", [sys.executable, "ci/check_no_secrets.py"])
    rc_pytest = run_step("pytest", [sys.executable, "-m", "pytest"])
    rc_vitest = run_step("npm test", [npm_bin, "--prefix", "web", "test"])

    for rc in (rc_rng, rc_fit, rc_rec, rc_sec, rc_pytest, rc_vitest):
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
