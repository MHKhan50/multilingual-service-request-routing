from .orchestrator import CivicBridgeOrchestrator
from .scenarios import SCENARIOS


def run_benchmark():
    agent = CivicBridgeOrchestrator()
    rows = []
    for case in SCENARIOS:
        result = agent.run(case["request"], case["facts"])
        rows.append(
            {
                "case_id": case["case_id"],
                "expected_topic": case["expected_topic"],
                "predicted_topic": result["topic"],
                "topic_correct": result["topic"] == case["expected_topic"],
                "evidence_retrieved": bool(result["evidence"]),
                "audit_passed": result["audit"]["passed"],
                "missing_fact_count": len(result["assessment"]["missing_facts"]),
            }
        )
    n = len(rows)
    return {
        "benchmark": "CivicBridge-AgentBench",
        "version": "0.1.0",
        "cases": n,
        "topic_accuracy": sum(r["topic_correct"] for r in rows) / n if n else 0.0,
        "evidence_retrieval_rate": sum(r["evidence_retrieved"] for r in rows) / n if n else 0.0,
        "audit_pass_rate": sum(r["audit_passed"] for r in rows) / n if n else 0.0,
        "rows": rows,
        "limitations": "Five synthetic fixtures only; descriptive smoke benchmark, not empirical evidence.",
    }
