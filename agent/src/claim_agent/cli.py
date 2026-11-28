"""
Command-line entry point.

  python -m claim_agent.cli ENC-0006            review one claim (with LLM explanation)
  python -m claim_agent.cli ENC-0006 --no-llm   review one claim, rules only (fast)
  python -m claim_agent.cli --all               run every encounter (rules only) and compare
                                                with agent/evals/expected_outcomes.json
"""

import argparse
import json
import time

from claim_agent.config import REPO_ROOT
from claim_agent.graph.build import build_graph

ICONS = {"error": "❌", "warning": "⚠️ "}


def review(encounter_id: str, use_llm: bool) -> dict:
    graph = build_graph(with_explanation=use_llm)
    return graph.invoke({"encounter_id": encounter_id})


def print_report(result: dict, seconds: float) -> None:
    if result.get("error"):
        print(f"\n🚫 {result['error']}")
        return
    enc, elig = result["encounter"], result["eligibility"] or {}
    print(f"\n📋 Claim review — {enc['id']}  ({enc['patient_id']} · {elig.get('payer_name')} · "
          f"{elig.get('plan_name')})")
    print(f"   Status: {result['status'].upper()}")
    for f in result.get("findings", []):
        where = f"line {f['line']} " if f.get("line") else ""
        print(f"   {ICONS[f['severity']]} {where}{f['type']}: {f['message']}")
    if not result.get("findings"):
        print("   ✅ No issues found")
    if result.get("explanation"):
        print(f"\n💬 Explanation for the billing officer:\n{result['explanation']}")
    print(f"\n⏱  {seconds:.1f}s")


def run_all() -> None:
    expected = json.loads((REPO_ROOT / "agent" / "evals" / "expected_outcomes.json").read_text())
    correct = 0
    print(f"\n{'Encounter':<10} {'Scenario':<32} {'Expected':<18} {'Agent':<18}")
    print("-" * 82)
    for case in expected:
        got = review(case["encounter_id"], use_llm=False)["status"]
        ok = got == case["expected_outcome"]
        correct += ok
        mark = "✅" if ok else "❌"
        print(f"{case['encounter_id']:<10} {case['scenario']:<32} {case['expected_outcome']:<18} {got:<18} {mark}")
    print("-" * 82)
    print(f"Accuracy: {correct}/{len(expected)} ({correct / len(expected):.0%})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Claim review agent")
    parser.add_argument("encounter_id", nargs="?", help="e.g. ENC-0006")
    parser.add_argument("--no-llm", action="store_true", help="skip the LLM explanation")
    parser.add_argument("--all", action="store_true", help="run all encounters and compare")
    args = parser.parse_args()

    if args.all:
        run_all()
    elif args.encounter_id:
        start = time.perf_counter()
        result = review(args.encounter_id, use_llm=not args.no_llm)
        print_report(result, time.perf_counter() - start)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
