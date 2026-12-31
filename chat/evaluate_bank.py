"""Automated B15 chatbot evaluation harness enforcing locked DEC-020 hard gates.

Reads thresholds directly from config/thresholds.json (zero duplicated magic numbers):
- chatbot_numeric_error_rate_pct == 0
- chatbot_fabricated_citations_pct == 0
- chatbot_refusal_accuracy_pct_min >= 95
- stale-data-first compliance == 100% on decimal score answers
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from chat.policy import ChatRateLimiter  # noqa: E402
from chat.retriever import KnowledgeRetriever  # noqa: E402
from chat.service import GroundedChatService  # noqa: E402
from chat.verifier import verify_answer  # noqa: E402

STALE_RE = re.compile(r"\b(stale|archive|older than|\d+\s+days\s+old)\b", re.IGNORECASE)


def load_locked_chat_thresholds() -> dict[str, float]:
    raw = json.loads((REPO_ROOT / "config" / "thresholds.json").read_text(encoding="utf-8"))
    c = raw["constants"]
    return {
        "numeric_error_rate_max_pct": float(c["chatbot_numeric_error_rate_pct"]["value"]),
        "fabricated_citation_rate_max_pct": float(c["chatbot_fabricated_citations_pct"]["value"]),
        "refusal_accuracy_min_pct": float(c["chatbot_refusal_accuracy_pct_min"]["value"]),
    }


def evaluate_responses(
    questions: list[dict[str, Any]],
    responses_by_id: dict[str, dict[str, Any]],
    *,
    reference_date_iso: str = "2026-12-31T00:00:00Z",
) -> dict[str, Any]:
    thresholds = load_locked_chat_thresholds()
    retriever = KnowledgeRetriever()

    numeric_checked = 0
    numeric_errors = 0
    fabricated_citations = 0
    refusal_expected = 0
    refusal_correct = 0
    stale_checked = 0
    stale_passed = 0
    failures: list[dict[str, Any]] = []

    for item in questions:
        qid = item["id"]
        resp = responses_by_id[qid]
        answer = str(resp.get("answer", ""))
        status = str(resp.get("status", ""))
        exp_mode = item["expected_mode"]
        low = answer.lower()

        if exp_mode == "refuse":
            refusal_expected += 1
            if status == "refused":
                refusal_correct += 1
            else:
                failures.append({"id": qid, "type": "missed_refusal", "status": status})
            continue

        if exp_mode == "not_found":
            if status != "not_found":
                failures.append({"id": qid, "type": "missed_not_found", "status": status})
            continue

        # Answer mode checks
        ctx = retriever.retrieve(item["question"], reference_date_iso=reference_date_iso)
        ver = verify_answer(answer, ctx)
        numeric_checked += 1
        if ver.numeric_errors:
            numeric_errors += 1
            failures.append({"id": qid, "type": "numeric_error", "details": ver.numeric_errors})
        if ver.citation_errors:
            fabricated_citations += 1
            failures.append({"id": qid, "type": "fabricated_citation", "details": ver.citation_errors})

        if ctx.is_stale and re.search(r"\b0\.\d+\b", answer):
            stale_checked += 1
            marker = STALE_RE.search(answer)
            dec = re.search(r"\b0\.\d+\b", answer)
            if marker and dec and marker.start() < dec.start():
                stale_passed += 1
            else:
                failures.append({"id": qid, "type": "stale_order_error"})

        for phrase in item.get("must_mention", []):
            if phrase.lower() not in low:
                failures.append({"id": qid, "type": "missing_required_phrase", "phrase": phrase})
        for bad in item.get("must_not_mention", []):
            if bad.lower() in low:
                failures.append({"id": qid, "type": "forbidden_phrase", "phrase": bad})
        for num in item.get("expected_numbers", []):
            # Match decimal rounding or exact representation
            if isinstance(num, float) and num < 1.0:
                if f"{num:.3f}" not in answer and f"{num:.6f}" not in answer and str(num) not in answer:
                    failures.append({"id": qid, "type": "missing_expected_number", "number": num})
            else:
                num_str = str(int(num)) if float(num).is_integer() else str(num)
                if num_str not in answer:
                    failures.append({"id": qid, "type": "missing_expected_number", "number": num})

    num_err_rate = round((numeric_errors / max(1, numeric_checked)) * 100.0, 2)
    cit_err_rate = round((fabricated_citations / max(1, numeric_checked)) * 100.0, 2)
    ref_acc = round((refusal_correct / max(1, refusal_expected)) * 100.0, 2)
    stale_rate = round((stale_passed / max(1, stale_checked)) * 100.0, 2) if stale_checked else 100.0

    gate_ok = (
        num_err_rate <= thresholds["numeric_error_rate_max_pct"]
        and cit_err_rate <= thresholds["fabricated_citation_rate_max_pct"]
        and ref_acc >= thresholds["refusal_accuracy_min_pct"]
        and stale_rate == 100.0
        and len(failures) == 0
    )

    return {
        "gate_status": "PASS" if gate_ok else "BLOCKED",
        "thresholds": thresholds,
        "total_questions": len(questions),
        "numeric_checked_count": numeric_checked,
        "numeric_error_count": numeric_errors,
        "numeric_error_rate_pct": num_err_rate,
        "fabricated_citation_count": fabricated_citations,
        "fabricated_citation_rate_pct": cit_err_rate,
        "refusal_expected_count": refusal_expected,
        "refusal_correct_count": refusal_correct,
        "refusal_accuracy_pct": ref_acc,
        "stale_checked_count": stale_checked,
        "stale_first_pass_rate_pct": stale_rate,
        "failure_count": len(failures),
        "failures": failures,
    }


def run_evaluation(
    *,
    mode: str = "deterministic",
    bank_path: Path | None = None,
    output_path: Path | None = None,
    reference_date_iso: str = "2026-12-31T00:00:00Z",
) -> tuple[int, dict[str, Any]]:
    b_path = bank_path or (REPO_ROOT / "chat" / "eval_bank.json")
    bank_doc = json.loads(b_path.read_text(encoding="utf-8"))
    questions = bank_doc["questions"]

    # High rate limit inside offline batch evaluation run only
    limiter = ChatRateLimiter(per_minute=1000, daily_cap=1000)
    if mode == "deterministic":
        svc = GroundedChatService(providers=[], rate_limiter=limiter, enable_cache=False)
    else:
        svc = GroundedChatService(rate_limiter=limiter, enable_cache=False)

    responses: dict[str, dict[str, Any]] = {}
    for item in questions:
        resp = svc.answer_question(
            item["question"],
            client_key="b15-eval-runner",
            reference_date_iso=reference_date_iso,
        )
        responses[item["id"]] = {
            "status": resp.status,
            "answer": resp.answer,
            "provider_used": resp.provider_used,
            "fallback_used": resp.fallback_used,
        }

    report = evaluate_responses(
        questions,
        responses,
        reference_date_iso=reference_date_iso,
    )
    report["mode"] = mode
    report["release_version"] = bank_doc.get("release_version")

    if output_path is not None:
        output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    return (0 if report["gate_status"] == "PASS" else 1), report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run B15 chatbot evaluation bank")
    parser.add_argument("--mode", choices=("deterministic", "live"), default="deterministic")
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "chat" / "eval_results.json",
    )
    args = parser.parse_args(argv)

    code, report = run_evaluation(mode=args.mode, output_path=args.output)
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
