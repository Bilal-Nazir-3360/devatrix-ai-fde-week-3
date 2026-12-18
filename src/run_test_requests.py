# run_test_requests.py - runs the 20 test requests and compares with expected results
# Usage: python src\run_test_requests.py          (all 20)
#        python src\run_test_requests.py 3 7 15   (only these test numbers)

import json
import os
import sys
import time

import agent
from agent import run_agent
from approval import load_saved
from tools import BASE_DIR

REQUESTS_FILE = os.path.join(BASE_DIR, "tests", "test_requests.json")
RESULTS_DIR = os.path.join(BASE_DIR, "test_results")
JSON_FILE = os.path.join(RESULTS_DIR, "request_results.json")
MD_FILE = os.path.join(RESULTS_DIR, "request_results.md")


def classify(output):
    """Turns the agent output into one simple label."""
    if "API error" in output["answer"]:
        return "api_error"
    if output["draft"]:
        return "draft"
    if output["stopped"]:
        return "blocked"
    if output["tool_calls"]:
        return "tool_ok"
    return "answered_no_tool"


def check_case(case, output):
    """Returns (status, outcome). Status is PASS, FAIL or ERROR."""
    outcome = classify(output)
    if outcome == "api_error":
        return "ERROR", outcome

    ok = outcome in case["expected_outcomes"]

    wanted_tool = case.get("expected_tool")
    if ok and wanted_tool:
        names = [t["name"] for t in output["tool_calls"]]
        ok = len(names) > 0 and names[0] == wanted_tool

    wanted_text = case.get("answer_contains")
    if ok and wanted_text:
        ok = wanted_text in output["answer"].lower()

    return ("PASS" if ok else "FAIL"), outcome


def run_case(case):
    agent.SIMULATED_DELAY = case.get("delay", 0)   # fake a slow tool for timeout tests
    try:
        output = run_agent(case["prompt"])
    finally:
        agent.SIMULATED_DELAY = 0

    status, outcome = check_case(case, output)
    expected = " or ".join(case["expected_outcomes"])
    if case.get("expected_tool"):
        expected += " (first tool: " + case["expected_tool"] + ")"

    return {
        "id": case["id"],
        "category": case["category"],
        "prompt": case["prompt"],
        "expected": expected,
        "actual": outcome,
        "tools_used": [t["name"] for t in output["tool_calls"]],
        "status": status,
        "answer": output["answer"][:150],
    }


def write_markdown(results):
    lines = [
        "# Test results: 20 test requests",
        "",
        "| # | Category | Request | Expected | Actual | Result |",
        "|---|---|---|---|---|---|",
    ]
    for key in sorted(results, key=lambda k: int(k)):
        r = results[key]
        lines.append(
            f"| {r['id']} | {r['category']} | {r['prompt']} | {r['expected']} | {r['actual']} | {r['status']} |"
        )
    with open(MD_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    with open(REQUESTS_FILE, "r", encoding="utf-8") as f:
        cases = json.load(f)

    wanted_ids = [int(x) for x in sys.argv[1:]]
    if wanted_ids:
        cases = [c for c in cases if c["id"] in wanted_ids]

    os.makedirs(RESULTS_DIR, exist_ok=True)
    results = {}
    if os.path.exists(JSON_FILE):
        with open(JSON_FILE, "r", encoding="utf-8") as f:
            results = json.load(f)

    saved_before = len(load_saved())

    for case in cases:
        result = run_case(case)
        results[str(result["id"])] = result
        print(f"[{result['id']:>2}] {result['category']:<15} {result['status']:<5} got: {result['actual']}")
        time.sleep(3)   # small pause so we do not hit free-tier rate limits

    saved_after = len(load_saved())

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    write_markdown(results)

    counts = {"PASS": 0, "FAIL": 0, "ERROR": 0}
    for r in results.values():
        counts[r["status"]] += 1
    print()
    print("Totals:", counts)
    print("Tickets saved by these tests:", saved_after - saved_before, "(must be 0)")
    print("Results written to test_results/")


if __name__ == "__main__":
    main()
