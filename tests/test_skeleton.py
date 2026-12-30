"""B1 skeleton smoke tests (no application code, no simulated data)."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_DIRS = [
    "data/raw",
    "data/processed",
    "data/reference",
    "data/field",
    "config",
    "pipeline",
    "models",
    "release",
    "service",
    "web",
    "chat",
    "docs",
    "tests",
    "ci",
    ".github/workflows",
]


def test_required_top_level_layout_exists() -> None:
    missing = [rel for rel in REQUIRED_DIRS if not (REPO_ROOT / rel).is_dir()]
    assert not missing, f"Missing required directories: {missing}"


def test_no_dotenv_file_present_in_repo_root() -> None:
    dotenv_files = [
        p.name
        for p in REPO_ROOT.iterdir()
        if p.is_file() and (p.name == ".env" or p.name.startswith(".env."))
        and p.name != ".env.example"
    ]
    assert not dotenv_files, f"Forbidden secret env file(s) found: {dotenv_files}"
