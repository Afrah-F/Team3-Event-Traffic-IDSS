
"""Integration of stadium optimization with knowledge and reasoning."""

import json
from pathlib import Path

from shared.schema import SimulationResult
from simulation import stadium_sim as sim

from knowledge.inference import evaluate_facts
from knowledge.explain import explain_recommendation
from knowledge.risk import analyze_risk


def test_scenario(scenario):

    folder = Path(f"results/stadium_optimization_{scenario}")

    print("\n" + "=" * 60)
    print(f"TESTING SCENARIO: {scenario.upper()}")
    print("=" * 60)

    data = json.loads(
        (folder / "comparison.json").read_text(
            encoding="utf-8"
        )
    )

    config = sim.scenario_config(scenario)

    baseline = SimulationResult(**data["baseline"])
    optimized = SimulationResult(**data["optimized"])

    print("\n===== BASELINE INFERENCE =====")

    baseline_inference = evaluate_facts(
        config,
        baseline.allocation_counts,
        baseline,
    )

    print(json.dumps(baseline_inference, indent=2))

    expected = "reject" if scenario == "high" else "accept"

    assert baseline_inference["decision"] == expected

    print("\n===== OPTIMIZED INFERENCE =====")

    optimized_inference = evaluate_facts(
        config,
        optimized.allocation_counts,
        optimized,
    )

    print(json.dumps(optimized_inference, indent=2))

    assert optimized_inference["decision"] == "accept"

    print("\n===== EXPLAINABLE AI =====")

    explanation = explain_recommendation(
        baseline,
        optimized,
        tolerance_s=0.01,
    )

    print(json.dumps(explanation, indent=2))

    assert explanation["recommendation"] == "optimized"

    print("\n===== RISK ANALYSIS =====")

    risk = analyze_risk(
        config,
        optimized.allocation_counts,
    )

    print(json.dumps(risk, indent=2))

    assert len(risk["cases"]) == 5

    print("\n===== VALIDATING ALL ALTERNATIVES =====")

    optimization_data = json.loads(
        (folder / "optimization_results.json").read_text(
            encoding="utf-8"
        )
    )

    alternatives = []

    for item in optimization_data["alternatives"]:

        candidate = SimulationResult(
            **{
                key: value
                for key, value in item.items()
                if key in SimulationResult.__dataclass_fields__
            }
        )

        inference = evaluate_facts(
            config,
            candidate.allocation_counts,
            candidate,
        )

        candidate_explanation = explain_recommendation(
            baseline,
            candidate,
            tolerance_s=0.01,
        )

        alternatives.append({
            "alternative_id": item["alternative_id"],
            "is_recommended": item["is_recommended"],
            "simulation": candidate.to_dict(),
            "inference": inference,
            "explanation": candidate_explanation,
        })

    accepted = sum(
        item["inference"]["decision"] == "accept"
        for item in alternatives
    )

    print("Total alternatives:", len(alternatives))
    print("Accepted alternatives:", accepted)

    assert len(alternatives) > 1
    assert accepted == len(alternatives)

    payload = {
        "scenario": config.scenario_id,
        "network_version": config.network_version,
        "vehicle_count": config.vehicle_count,
        "baseline_inference": baseline_inference,
        "optimized_inference": optimized_inference,
        "explanation": explanation,
        "risk_analysis": risk,
        "alternatives": alternatives,
    }

    output = folder / "knowledge_results.json"

    output.write_text(
        json.dumps(payload, indent=2, allow_nan=False),
        encoding="utf-8",
    )

    print("\nKnowledge results saved:", output)

    print(
        f"\n{scenario.upper()} SCENARIO "
        "KNOWLEDGE INTEGRATION PASSED"
    )

    return {
        "scenario": scenario,
        "vehicles": config.vehicle_count,
        "baseline_decision": baseline_inference["decision"],
        "optimized_decision": optimized_inference["decision"],
        "baseline_delay_s": baseline.average_delay_s,
        "optimized_delay_s": optimized.average_delay_s,
        "delay_reduction_pct": (
            -explanation["comparison"]["delay_change_pct"]
            if explanation["comparison"]["delay_change_pct"] is not None
            else None
        ),
        "total_alternatives": len(alternatives),
        "accepted_alternatives": accepted,
        "risk_cases": len(risk["cases"]),
        "status": "passed",
    }


def main():

    summaries = []

    for scenario in ("low", "medium", "high"):
        summaries.append(test_scenario(scenario))

    total_alternatives = sum(
        item["total_alternatives"]
        for item in summaries
    )

    total_accepted = sum(
        item["accepted_alternatives"]
        for item in summaries
    )

    summary = {
        "scenarios": summaries,
        "total_scenarios": len(summaries),
        "total_alternatives": total_alternatives,
        "total_accepted_alternatives": total_accepted,
        "status": "passed",
    }

    output = Path("results/stadium_integration_summary.json")

    output.write_text(
        json.dumps(summary, indent=2, allow_nan=False),
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("FINAL INTEGRATION SUMMARY")
    print("=" * 60)

    for item in summaries:
        print(
            f"{item['scenario'].upper()}: "
            f"{item['accepted_alternatives']}/"
            f"{item['total_alternatives']} accepted - PASSED"
        )

    print("\nTotal scenarios:", len(summaries))
    print("Total alternatives:", total_alternatives)
    print("Total accepted alternatives:", total_accepted)
    print("Summary saved:", output)

    print("\nALL THREE SCENARIOS PASSED")
    print("STADIUM + OPTIMIZATION + KNOWLEDGE INTEGRATION PASSED")


if __name__ == "__main__":
    main()
