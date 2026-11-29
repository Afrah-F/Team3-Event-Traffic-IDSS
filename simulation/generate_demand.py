"""Generate scenario demand (route files + SUMO configs) for the stadium network.

Uses the shared configuration (config/scenarios.json) unchanged:
vehicle counts, baseline route weights, departure window and seed.

For every scenario this writes, in simulation/:
    <scenario>.rou.xml    baseline vehicles (gate allocation from baseline weights)
    <scenario>.sumocfg    ready-to-run config (sumo / sumo-gui) incl. GUI settings
plus the task-plan handoff files for the default (medium) scenario:
    routes.rou.xml        same vehicles as medium.rou.xml
    simulation.sumocfg    runs network.net.xml + routes.rou.xml

Library use (e.g. for a dashboard or a custom allocation):
    from simulation.generate_demand import generate_demand
    generate_demand("high", allocation={"R1": 150, ...})
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import stadium_sim as sim  # noqa: E402

DEFAULT_SCENARIO = "medium"


def generate_demand(scenario: str, allocation: dict[str, int] | None = None,
                    output_dir: Path = BASE, write_config: bool = True,
                    file_stem: str | None = None) -> Path:
    shared = sim.load_scenarios()
    mapping = sim.load_mapping()
    config = sim.scenario_config(scenario, shared, mapping)
    if allocation is None:
        allocation = sim.baseline_allocation(config.vehicle_count,
                                             shared["baseline_route_weights"])
    output_dir = Path(output_dir)
    route_file = sim.write_route_file(config, allocation, config.seed,
                                      output_dir / f"{file_stem or scenario}.rou.xml", mapping)
    if write_config:
        sim.write_sumocfg(output_dir / f"{file_stem or scenario}.sumocfg", route_file,
                          seed=config.seed)

    print(f"--- {scenario.upper()} ({config.vehicle_count} vehicles, "
          f"{config.departure_window_s:g} s window, seed {config.seed}) ---")
    for route in sim.ROUTE_IDS:
        print(f"  {route}: {allocation[route]:4d} vehicles "
              f"(capacity {config.route_capacity[route]})")
    for warning in sim.capacity_warnings(config, allocation):
        print(f"  WARNING: {warning}")
    print(f"  Created: {route_file.name}")
    return route_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("scenarios", nargs="*", help="default: all scenarios in scenarios.json")
    args = parser.parse_args()
    shared = sim.load_scenarios()
    scenarios = args.scenarios or list(shared["scenarios"])
    for scenario in scenarios:
        generate_demand(scenario)
    if DEFAULT_SCENARIO in scenarios:
        generate_demand(DEFAULT_SCENARIO, write_config=False, file_stem="routes")
        sim.write_sumocfg(BASE / "simulation.sumocfg", BASE / "routes.rou.xml",
                          seed=shared["seed"])
        print(f"\nroutes.rou.xml + simulation.sumocfg -> {DEFAULT_SCENARIO} scenario")


if __name__ == "__main__":
    main()
