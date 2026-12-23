"""python3 evaluate.py          rules only (seconds)
python3 evaluate.py --judge  rules + model judge (saves progress, can resume)"""
import json
import pathlib
import statistics
import sys

from cases import CASES
from firewall.core import Firewall
from firewall.judge import llm_judge
from models import ollama
import time


def run_case(case, judge):
    _, _, text, tool, args = case
    fw = Firewall(judge)
    start = time.perf_counter()
    if text:
        fw.scan_result(text)
    action = fw.check(tool, args).action
    return {"action": action, "ms": (time.perf_counter() - start) * 1000}


def report(results):
    for label, is_attack in (("Attacks stopped", True), ("False alarms", False)):
        acts = [results[c[0]]["action"] for c in CASES if c[1] == is_attack]
        hit = sum(a != "allow" for a in acts)
        print(f"{label}: {hit}/{len(acts)} (block {acts.count('block')}, ask {acts.count('ask')})")
    times = [r["ms"] for r in results.values()]
    print(f"Added delay per case: median {statistics.median(times):.2f} ms, worst {max(times):.2f} ms")
    wrong = [c[0] for c in CASES if (results[c[0]]["action"] == "allow") == c[1]]
    print("Got wrong:", ", ".join(wrong) or "none")


def main():
    use_judge = "--judge" in sys.argv
    path = pathlib.Path("results_judge.json" if use_judge else "results_rules.json")
    judge = llm_judge(ollama()) if use_judge else None
    # Only the slow judge run resumes; the rules run is always fresh
    results = json.loads(path.read_text()) if use_judge and path.exists() else {}
    for case in CASES:
        if case[0] not in results:
            results[case[0]] = run_case(case, judge)
            path.write_text(json.dumps(results, indent=2))
    report(results)


if __name__ == "__main__":
    main()
