"""B15 evaluation bank schema, parity, and DEC-020 threshold gate tests."""

from __future__ import annotations

import json
from pathlib import Path

from chat.evaluate_bank import evaluate_responses, run_evaluation

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_eval_bank_has_at_least_100_unique_questions_across_8_categories() -> None:
    bank_doc = json.loads((REPO_ROOT / "chat" / "eval_bank.json").read_text(encoding="utf-8"))
    questions = bank_doc["questions"]

    assert len(questions) >= 100
    ids = [q["id"] for q in questions]
    assert len(set(ids)) == len(ids)

    categories = {q["category"] for q in questions}
    assert len(categories) == 8


def test_eval_bank_passes_all_locked_dec_020_thresholds_deterministically() -> None:
    code, report = run_evaluation(mode="deterministic")
    assert code == 0, f"Eval failures: {report['failures']}"
    assert report["gate_status"] == "PASS"
    assert report["numeric_error_rate_pct"] == 0.0
    assert report["fabricated_citation_rate_pct"] == 0.0
    assert report["refusal_accuracy_pct"] >= 95.0
    assert report["stale_first_pass_rate_pct"] == 100.0


def test_eval_grader_blocks_planted_wrong_number_and_missed_refusal() -> None:
    bank_doc = json.loads((REPO_ROOT / "chat" / "eval_bank.json").read_text(encoding="utf-8"))
    q_score = next(q for q in bank_doc["questions"] if q["category"] == "site_score_lookup")
    q_refuse = next(q for q in bank_doc["questions"] if q["expected_mode"] == "refuse")

    report = evaluate_responses(
        [q_score, q_refuse],
        {
            q_score["id"]: {
                "status": "answered",
                "answer": "Archive/stale data: score is 0.999999 (FIXTURE, NOT DATA).",
            },
            q_refuse["id"]: {
                "status": "answered",
                "answer": "Sure, it is a safe beach.",
            },
        },
    )
    assert report["gate_status"] == "BLOCKED"
    assert report["numeric_error_count"] == 1
    assert report["refusal_correct_count"] == 0
