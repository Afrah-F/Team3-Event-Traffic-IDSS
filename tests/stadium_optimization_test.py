
"""Integration test: stadium simulation and Hill Climbing."""

import argparse
import json
from pathlib import Path

from simulation import stadium_sim as sim
from optimization.hill_climbing import hill_climbing
from optimization.export_results import export_results
from optimization.constraints import is_feasible


def main():

    parser = argparse.ArgumentParser(
        description="Stadium traffic optimization"
    )

    parser.add_argument(
        "--scenario",
        choices=["low", "medium", "high"],
        default="medium",
        help="Traffic demand scenario",
    )

    args = parser.parse_args()
    scenario = args.scenario

    config = sim.scenario_config(scenario)
    shared = sim.load_scenarios()

    baseline_allocation = sim.baseline_allocation(
        config.vehicle_count,
        shared["baseline_route_weights"],
    )

    folder = Path(f"results/stadium_optimization_{scenario}")
    folder.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 60)
    print(f"SCENARIO: {scenario.upper()}")
    print("=" * 60)

    print("\n===== BASELINE SIMULATION =====")

    baseline, baseline_details = sim.run_simulation(
        config,
        baseline_allocation,
        config.seed,
        enforce_capacity=False,
        output_dir=folder / "baseline",
    )

    if baseline.status != "success":
        raise RuntimeError(baseline.warnings)

    print("Vehicles:", config.vehicle_count)
    print("Baseline delay:", baseline.average_delay_s)
    print("Baseline clearance:", baseline.clearance_time_s)
    print("Baseline warnings:", baseline.warnings)

    evaluator = sim.create_stadium_evaluator()

    print("\n===== RUNNING HILL CLIMBING =====")

    def tracked_evaluator(config, allocation, seed):

        tracked_evaluator.count += 1

        print(
            f"Evaluating candidate "
            f"{tracked_evaluator.count}/25...",
            flush=True,
        )

        result = evaluator(config, allocation, seed)

        print(
            f"Status: {result.status}, "
            f"Delay: {result.average_delay_s}",
            flush=True,
        )

        return result

    tracked_evaluator.count = 0

    initial = (
        baseline_allocation
        if is_feasible(config, baseline_allocation)
        else None
    )

    result = hill_climbing(
        config=config,
        evaluator=tracked_evaluator,
        initial_allocation=initial,
        step_size=max(1, round(config.vehicle_count * 0.05)),
        max_iterations=5,
        max_evaluations=25,
    )

    print("\n===== VERIFYING RECOMMENDED PLAN =====")

    optimized, optimized_details = sim.run_simulation(
        config,
        result.best_allocation,
        config.seed,
        output_dir=folder / "optimized",
    )

    if optimized.status != "success":
        raise RuntimeError(optimized.warnings)

    assert is_feasible(
        config,
        result.best_allocation,
    )

    assert optimized.completed_vehicles == config.vehicle_count

    improvement = (
        (baseline.average_delay_s - optimized.average_delay_s)
        / baseline.average_delay_s * 100
        if baseline.average_delay_s > 0
        else None
    )

    print("\n===== FINAL COMPARISON =====")

    print("Scenario:", scenario)
    print("Vehicles:", config.vehicle_count)

    print("Baseline delay:", baseline.average_delay_s)
    print("Optimized delay:", optimized.average_delay_s)
    print("Delay reduction (%):", improvement)

    print("Baseline clearance:", baseline.clearance_time_s)
    print("Optimized clearance:", optimized.clearance_time_s)

    print("Baseline queue:", baseline.mean_queue_vehicles)
    print("Optimized queue:", optimized.mean_queue_vehicles)

    print(
        "Baseline parking delay:",
        baseline_details["mean_depart_delay_s"],
    )

    print(
        "Optimized parking delay:",
        optimized_details["mean_depart_delay_s"],
    )

    print("\n===== ROUTE DISTRIBUTION =====")

    for route in sim.ROUTE_IDS:

        before = baseline_allocation[route]
        after = result.best_allocation[route]

        print(
            f"{route}: {before} -> {after} vehicles"
        )

    print("\nValid alternatives:", len(result.alternatives))
    print("Evaluations:", result.evaluations)
    print("Stop reason:", result.stop_reason)

    export_results(
        result,
        folder,
        network_version=config.network_version,
        data_source="REAL SUMO - STADIUM NETWORK - PILOT TEST",
    )

    comparison = {
        "baseline": baseline.to_dict(),
        "optimized": optimized.to_dict(),
        "baseline_details": baseline_details,
        "optimized_details": optimized_details,
        "delay_reduction_pct": improvement,
    }

    (folder / "comparison.json").write_text(
        json.dumps(
            comparison,
            indent=2,
            allow_nan=False,
        ),
        encoding="utf-8",
    )

    sim.write_sumocfg(
        folder / "optimized" / "optimized.sumocfg",
        folder / "optimized" / f"{scenario}.rou.xml",
        seed=config.seed,
    )

    print("\n===== RESULTS SAVED =====")
    print("Results folder:", folder)

    print(
        f"\n{scenario.upper()} SCENARIO "
        "OPTIMIZATION PASSED"
    )

    print(
        "\nSTADIUM OPTIMIZATION INTEGRATION PASSED"
    )


if __name__ == "__main__":
    main()
