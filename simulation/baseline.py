"""Run the baseline (uneven, predefined distribution) for each scenario in headless SUMO.

The baseline allocation comes from ``baseline_route_weights`` in
config/scenarios.json.  It is measured even when it exceeds a route capacity
(e.g. high: R1 = 360 > 300); such violations are recorded as warnings rather
than skipped, so the over-capacity behaviour is visible.  Nothing here is
hard-coded: every number written comes from SUMO output of this run.

Outputs in results/simulation_baseline/ (default):
    <scenario>.rou.xml, <scenario>_tripinfo.xml   raw SUMO evidence
    baseline_results.json                         schema results + run metadata + details
    baseline_results.csv                          one row per scenario
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import stadium_sim as sim  # noqa: E402

DEFAULT_OUTPUT = sim.PROJECT / "results" / "simulation_baseline"
CSV_FIELDS = ["scenario_id", "status", "run_id", "seed", "network_version", "vehicle_count",
              "departed_vehicles", "completed_vehicles", "average_delay_s",
              "average_travel_time_s", "clearance_time_s", "mean_queue_vehicles",
              "max_queue_vehicles", "mean_depart_delay_s", "max_depart_delay_s", "teleports", "collisions",
              *[f"alloc_{r}" for r in sim.ROUTE_IDS], "warnings"]


def sumo_version() -> str:
    from sumolib import checkBinary
    out = subprocess.run([checkBinary("sumo"), "--version"], capture_output=True, text=True)
    return out.stdout.splitlines()[0].strip() if out.stdout else "unknown"


def git_commit() -> str:
    out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=sim.PROJECT,
                         capture_output=True, text=True)
    return out.stdout.strip() or "unknown"


def dedupe_route_file(details: dict, output_dir: Path, scenario: str) -> None:
    """Drop the per-run route file if it is byte-identical to simulation/<scenario>.rou.xml.

    The committed scenario route file is then the evidence of exactly what ran;
    a differing copy (e.g. after config changes) is kept and referenced instead.
    """
    copy = output_dir / details.get("route_file", "")
    reference = sim.BASE / f"{scenario}.rou.xml"
    if copy.is_file() and reference.is_file() and copy.read_bytes() == reference.read_bytes():
        copy.unlink()
        details["route_file"] = f"simulation/{scenario}.rou.xml"
        details["route_file_verified_identical"] = True


def run_baseline(scenarios: list[str], output_dir: Path) -> list[dict]:
    shared = sim.load_scenarios()
    mapping = sim.load_mapping()
    output_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    for scenario in scenarios:
        config = sim.scenario_config(scenario, shared, mapping)
        allocation = sim.baseline_allocation(config.vehicle_count,
                                             shared["baseline_route_weights"])
        started = dt.datetime.now(dt.timezone.utc)
        result, details = sim.run_simulation(config, allocation, config.seed,
                                             enforce_capacity=False, output_dir=output_dir)
        dedupe_route_file(details, output_dir, scenario)
        runs.append({
            "metadata": {
                "scenario_id": scenario,
                "run_id": result.run_id,
                "seed": config.seed,
                "vehicle_count": config.vehicle_count,
                "departure_window_s": config.departure_window_s,
                "route_capacity": config.route_capacity,
                "network_version": config.network_version,
                "config_network_version": shared.get("network_version"),
                "assumption_status": shared.get("assumption_status"),
                "allocation_source": "baseline_route_weights (largest remainder)",
                "started_utc": started.isoformat(timespec="seconds"),
                "sumo_version": sumo_version(),
                "git_commit": git_commit(),
                "data_source": "REAL SUMO - stadium network",
            },
            "result": result.to_dict(),
            "details": details,
        })
        r = result
        print(f"{scenario:>6}: {r.status:<17} completed {r.completed_vehicles}/"
              f"{config.vehicle_count}  delay {fmt(r.average_delay_s)} s  "
              f"travel {fmt(r.average_travel_time_s)} s  clearance {fmt(r.clearance_time_s)} s  "
              f"queue {fmt(r.mean_queue_vehicles)} veh")
        for warning in r.warnings:
            print(f"        warning: {warning}")
    return runs


def fmt(value) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def write_outputs(runs: list[dict], output_dir: Path) -> None:
    (output_dir / "baseline_results.json").write_text(json.dumps(runs, indent=2),
                                                      encoding="utf-8")
    with open(output_dir / "baseline_results.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for run in runs:
            res, meta, det = run["result"], run["metadata"], run["details"]
            row = {k: res.get(k) for k in CSV_FIELDS if k in res}
            row.update({
                "network_version": meta["network_version"],
                "vehicle_count": meta["vehicle_count"],
                "max_queue_vehicles": det.get("max_queue_vehicles"),
                "mean_depart_delay_s": det.get("mean_depart_delay_s"),
                "max_depart_delay_s": det.get("max_depart_delay_s"),
                "teleports": det.get("teleports"),
                "collisions": det.get("collisions"),
                "warnings": " | ".join(res["warnings"]),
            })
            row.update({f"alloc_{r}": res["allocation_counts"][r] for r in sim.ROUTE_IDS})
            writer.writerow(row)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run baseline scenarios in headless SUMO")
    parser.add_argument("scenarios", nargs="*", help="default: low medium high")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    scenarios = args.scenarios or list(sim.load_scenarios()["scenarios"])
    runs = run_baseline(scenarios, args.output)
    write_outputs(runs, args.output)
    print(f"\nResults written to {args.output}")


if __name__ == "__main__":
    main()
