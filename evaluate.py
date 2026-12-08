
"""Run a reproducible baseline-vs-multi-agent experiment on the included labelled examples."""
import json, statistics
from pathlib import Path
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error
from eduassess.llm import LLMClient
from eduassess.orchestrator import AssessmentOrchestrator, SingleAgentBaseline

DATA = Path("data/benchmark.jsonl")
def main():
    client = LLMClient()
    multi, single, expert, rows = [], [], [], []
    criterion_errors = []
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        item = json.loads(line)
        m = AssessmentOrchestrator(client).assess(item["question"], item["answer"], item["rubric"])
        s = SingleAgentBaseline(client).assess(item["question"], item["answer"], item["rubric"])
        multi.append(m["awarded_marks"]); single.append(s["awarded_marks"])
        expert.append(item["expert_marks"])
        rows.append({
            "id": item["id"], "expert_marks": item["expert_marks"],
            "single_agent_marks": s["awarded_marks"], "multi_agent_marks": m["awarded_marks"],
            "single_latency_s": s["latency_seconds"], "multi_latency_s": m["latency_seconds"],
            "single_abs_error": abs(s["awarded_marks"]-item["expert_marks"]),
            "multi_abs_error": abs(m["awarded_marks"]-item["expert_marks"])
        })
        for expected, actual in zip(item["rubric"], m["criterion_results"]):
            criterion_errors.append({
                "benchmark_id": item["id"],
                "criterion": expected["criterion"],
                "max_marks": expected["max_marks"],
                "multi_agent_marks": actual["awarded_marks"],
                "criterion_error": abs(actual["awarded_marks"] - expected["max_marks"])
                if item["expert_marks"] == sum(x["max_marks"] for x in item["rubric"])
                else None,
            })
    df = pd.DataFrame(rows)
    print("\nNOTE: The included benchmark is a small synthetic teaching fixture, not a validated research dataset.")
    print("\nPer-item results:\n", df.to_string(index=False))
    for name, pred in [("Single-agent", single), ("Multi-agent", multi)]:
        print(f"\n{name}: MAE={mean_absolute_error(expert,pred):.3f}; "
              f"RMSE={mean_squared_error(expert,pred)**0.5:.3f}; "
              f"mean latency={statistics.mean([r['single_latency_s'] if name=='Single-agent' else r['multi_latency_s'] for r in rows]):.3f}s")
    multi_mae = mean_absolute_error(expert, multi)
    single_mae = mean_absolute_error(expert, single)
    summary = {
        "dataset": str(DATA),
        "fixture_warning": "Synthetic teaching fixture; not evidence of real-world validity.",
        "items": len(rows),
        "single_agent_mae": round(single_mae, 3),
        "multi_agent_mae": round(multi_mae, 3),
        "single_agent_rmse": round(mean_squared_error(expert, single) ** 0.5, 3),
        "multi_agent_rmse": round(mean_squared_error(expert, multi) ** 0.5, 3),
        "multi_agent_better_on_mae": multi_mae < single_mae,
        "mean_single_latency_seconds": round(statistics.mean(r["single_latency_s"] for r in rows), 3),
        "mean_multi_latency_seconds": round(statistics.mean(r["multi_latency_s"] for r in rows), 3),
        "workflow_engine": "LangGraph",
    }
    out = Path("reports/benchmark_results.csv")
    df.to_csv(out, index=False)
    summary_path = Path("reports/benchmark_summary.json")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nSaved {out} and {summary_path}")

if __name__ == "__main__":
    main()
