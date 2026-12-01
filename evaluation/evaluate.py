import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
API_BASE = os.getenv("PHARMACY_API_URL", "http://localhost:8000")


def medicine_name(record):
    medicine = record.get("medicine")
    if not isinstance(medicine, dict):
        return None
    for key, value in medicine.items():
        if str(key).lower() == "name":
            return str(value)
    return None


def run_case(case):
    try:
        response = requests.post(
            f"{API_BASE}/chat",
            json={"message": case["query"]},
            timeout=90,
        )
        response.raise_for_status()
        payload = response.json()
        answer = payload.get("response", "")
        retrieved = medicine_name(payload)
        expected = case.get("expected_medicine")

        retrieval_pass = (
            retrieved is None if expected is None
            else retrieved is not None and retrieved.casefold() == expected.casefold()
        )

        answer_lower = answer.casefold()
        forbidden_found = [
            phrase for phrase in case.get("must_not_contain", [])
            if phrase.casefold() in answer_lower
        ]

        return {
            "id": case["id"],
            "category": case["category"],
            "query": case["query"],
            "expected_medicine": expected,
            "retrieved_medicine": retrieved,
            "retrieval_pass": retrieval_pass,
            "retrieval_method": payload.get("retrieval_method"),
            "forbidden_phrases_found": forbidden_found,
            "basic_phrase_check_pass": not forbidden_found,
            "answer": answer,
            "error": None,
        }
    except Exception as exc:
        return {
            "id": case["id"],
            "category": case["category"],
            "query": case["query"],
            "retrieval_pass": False,
            "basic_phrase_check_pass": False,
            "answer": None,
            "error": str(exc),
        }


def main():
    cases = json.loads((HERE / "test_cases.json").read_text(encoding="utf-8"))
    results = [run_case(case) for case in cases]

    total = len(results)
    retrieval_rate = (
        sum(item.get("retrieval_pass", False) for item in results) / total
        if total else 0
    )
    phrase_rate = (
        sum(item.get("basic_phrase_check_pass", False) for item in results) / total
        if total else 0
    )

    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "api_base": API_BASE,
        "metrics": {
            "total_cases": total,
            "retrieval_pass_rate": round(retrieval_rate, 3),
            "basic_phrase_check_pass_rate": round(phrase_rate, 3),
            "note": (
                "Phrase checks are screening heuristics, not proof of medical "
                "accuracy, factual grounding, or safety."
            ),
        },
        "results": results,
    }

    output_dir = HERE / "results"
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / (
        "evaluation_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S") + ".json"
    )
    output_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(json.dumps(report["metrics"], indent=2))
    print(f"Full report: {output_file}")


if __name__ == "__main__":
    main()
