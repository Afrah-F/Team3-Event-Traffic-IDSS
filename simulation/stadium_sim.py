"""Core SUMO run logic for the Team 3 stadium network (Student 1).

One code path generates demand and measures results for the baseline, the
scenario route files and Student 2's Hill Climbing evaluator, so baseline and
optimised candidates are always generated and measured identically.

Demand model (documented assumptions, see docs/Student1_Simulation.md):
* ``allocation_counts`` assigns each vehicle to an exit gate R1-R8.
* Vehicles are shuffled with ``random.Random(seed)`` exactly like
  ``optimization.traci_runner.generate_route_file`` and depart uniformly:
  vehicle ``k`` departs at ``k * departure_window_s / vehicle_count``.
* Vehicle ``k`` starts in parking lot ``LOTS[k % 4]`` (equal lot occupancy,
  origin independent of the assigned gate) and follows the shortest-time path
  from that lot to its gate.

Metric definitions (shared/schema.py ``SimulationResult``):
* average_delay_s       mean SUMO tripinfo ``timeLoss`` over all trips
* average_travel_time_s mean SUMO tripinfo ``duration`` over all trips
* clearance_time_s      simulation time of the last arrival (release at t=0)
* mean_queue_vehicles   mean over 1 s steps (t=1 .. last vehicle gone) of the
                        number of halting vehicles (speed < 0.1 m/s) summed
                        over every non-internal edge of the network
"""
from __future__ import annotations

import json
import random
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET
from functools import partial
from pathlib import Path
from statistics import mean
import os

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from shared.schema import (  # noqa: E402
    ROUTE_IDS,
    SimulationConfig,
    SimulationResult,
    validate_allocation,
    validate_route_counts,
)

CONFIG_FILE = PROJECT / "config" / "scenarios.json"
MAPPING_FILE = BASE / "route_mapping.json"
NETWORK_FILE = BASE / "network.net.xml"
ADDITIONAL_FILE = BASE / "stadium.add.xml"
GUI_SETTINGS_FILE = BASE / "gui-settings.xml"

LOTS = ("P1", "P2", "P3", "P4")
DEFAULT_MAX_SIMULATION_S = 14400

# Explicit SUMO default passenger car (Krauss model) so every run - baseline,
# calibration and optimisation - uses the same documented vehicle parameters.
VTYPE = {
    "id": "passenger_car", "vClass": "passenger", "length": "5.00", "minGap": "2.50",
    "accel": "2.6", "decel": "4.5", "sigma": "0.5", "tau": "1.0", "maxSpeed": "33.33",
    "speedDev": "0.1",
}


# --------------------------------------------------------------------------
# Shared inputs
# --------------------------------------------------------------------------
def load_scenarios() -> dict:
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))


def load_mapping() -> dict:
    if not MAPPING_FILE.is_file():
        raise FileNotFoundError("route_mapping.json missing - run simulation/build_network.py")
    mapping = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    if set(mapping["routes"]) != set(ROUTE_IDS):
        raise ValueError("route_mapping.json must contain R1-R8")
    for route, by_lot in mapping["routes"].items():
        if set(by_lot) != set(LOTS):
            raise ValueError(f"route_mapping.json: {route} must have paths from {LOTS}")
    return mapping


def scenario_config(scenario: str, shared: dict | None = None,
                    mapping: dict | None = None) -> SimulationConfig:
    shared = shared or load_scenarios()
    mapping = mapping or load_mapping()
    return SimulationConfig(
        scenario_id=scenario,
        vehicle_count=shared["scenarios"][scenario]["vehicle_count"],
        route_capacity=dict(shared["route_capacity"]),
        departure_window_s=shared["departure_window_s"],
        seed=shared["seed"],
        network_version=mapping["network_version"],
    )


def baseline_allocation(vehicle_count: int, weights: dict[str, float]) -> dict[str, int]:
    """Exact integer counts from the shared baseline weights (largest remainder)."""
    from fractions import Fraction

    if set(weights) != set(ROUTE_IDS):
        raise ValueError("baseline_route_weights must contain R1-R8")
    w = {r: Fraction(str(weights[r])) for r in ROUTE_IDS}
    total = sum(w.values())
    raw = {r: w[r] * vehicle_count / total for r in ROUTE_IDS}
    counts = {r: int(raw[r]) for r in ROUTE_IDS}
    remaining = vehicle_count - sum(counts.values())
    for r in sorted(ROUTE_IDS, key=lambda r: raw[r] - counts[r], reverse=True)[:remaining]:
        counts[r] += 1
    return counts


def capacity_warnings(config: SimulationConfig, allocation: dict[str, int]) -> list[str]:
    warnings = []
    for route in ROUTE_IDS:
        if allocation[route] > config.route_capacity[route]:
            warnings.append(
                f"{route} allocation {allocation[route]} exceeds modeled capacity "
                f"{config.route_capacity[route]} per {config.departure_window_s:g} s window")
    if sum(config.route_capacity.values()) < config.vehicle_count:
        warnings.append("Total modeled route capacity is below vehicle_count")
    return warnings


# --------------------------------------------------------------------------
# Demand generation
# --------------------------------------------------------------------------
def vehicle_assignments(config: SimulationConfig, allocation: dict[str, int],
                        seed: int) -> list[tuple[str, str, float]]:
    """Return (gate route, parking lot, depart time) per vehicle index."""
    validate_route_counts(allocation, label="allocation_counts")
    if sum(allocation.values()) != config.vehicle_count:
        raise ValueError("Allocation total must equal vehicle_count")
    gates: list[str] = []
    for route in ROUTE_IDS:
        gates.extend([route] * allocation[route])
    random.Random(seed).shuffle(gates)
    return [(gate, LOTS[k % len(LOTS)], k * config.departure_window_s / config.vehicle_count)
            for k, gate in enumerate(gates)]


def write_route_file(config: SimulationConfig, allocation: dict[str, int], seed: int,
                     output_path: str | Path, mapping: dict | None = None) -> Path:
    mapping = mapping or load_mapping()
    root = ET.Element("routes")
    root.append(ET.Comment(
        f" scenario={config.scenario_id} vehicles={config.vehicle_count} "
        f"window={config.departure_window_s:g}s seed={seed} network={config.network_version} "
        f"allocation={json.dumps(allocation)} "))
    ET.SubElement(root, "vType", {**VTYPE, "maxSpeed": f"{config.vehicle_speed_kmh / 3.6:.6f}"})
    for route in ROUTE_IDS:
        for lot in LOTS:
            ET.SubElement(root, "route", id=f"{lot}_{route}",
                          edges=mapping["routes"][route][lot],
                          color=mapping["gates"][route]["color"])
    for k, (gate, lot, depart) in enumerate(vehicle_assignments(config, allocation, seed)):
        ET.SubElement(root, "vehicle", id=f"car_{k}", type=VTYPE["id"], route=f"{lot}_{gate}",
                      depart=f"{depart:.3f}", departLane="best", departSpeed="max")
    ET.indent(root, space="    ")
    output_path = Path(output_path)
    ET.ElementTree(root).write(output_path, encoding="utf-8", xml_declaration=True)
    return output_path


def write_sumocfg(path: Path, route_file: Path, *, tripinfo: Path | None = None,
                  seed: int, end_s: int = DEFAULT_MAX_SIMULATION_S, gui: bool = True) -> Path:
    """Write a .sumocfg using paths relative to its own folder."""
    def rel(p: Path) -> str:
        import os
        return Path(os.path.relpath(Path(p).resolve(), path.parent.resolve())).as_posix()

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<configuration>",
        "    <input>",
        f'        <net-file value="{rel(NETWORK_FILE)}"/>',
        f'        <route-files value="{rel(route_file)}"/>',
        f'        <additional-files value="{rel(ADDITIONAL_FILE)}"/>',
        "    </input>",
        "    <time>",
        '        <begin value="0"/>',
        f'        <end value="{end_s}"/>',
        '        <step-length value="1"/>',
        "    </time>",
        "    <processing>",
        '        <time-to-teleport value="-1"/>',
        "    </processing>",
        "    <random_number>",
        f'        <seed value="{seed}"/>',
        "    </random_number>",
    ]
    if tripinfo is not None:
        lines += ["    <output>",
                  f'        <tripinfo-output value="{rel(tripinfo)}"/>',
                  '        <tripinfo-output.write-unfinished value="true"/>',
                  "    </output>"]
    if gui:
        lines += ["    <gui_only>",
                  f'        <gui-settings-file value="{rel(GUI_SETTINGS_FILE)}"/>',
                  "    </gui_only>"]
    lines.append("</configuration>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# Simulation + measurement
# --------------------------------------------------------------------------
def run_simulation(config: SimulationConfig, allocation_counts: dict[str, int], seed: int, *,
                   enforce_capacity: bool = True, output_dir: str | Path | None = None,
                   max_simulation_s: int = DEFAULT_MAX_SIMULATION_S,
                   network_path: str | Path = NETWORK_FILE,
                   mapping: dict | None = None) -> tuple[SimulationResult, dict]:
    """Run one SUMO simulation and return (SimulationResult, supplementary details).

    enforce_capacity=True mirrors Student 2's evaluator: allocations violating
    ``validate_allocation`` are returned as ``infeasible`` without simulating.
    The baseline uses enforce_capacity=False so an over-capacity baseline is
    still measured (with warnings) instead of silently skipped.
    """
    import traci
    from sumolib import checkBinary

    result = SimulationResult(status="simulation_failed", scenario_id=config.scenario_id,
                              run_id=uuid.uuid4().hex, seed=seed,
                              allocation_counts=dict(allocation_counts))
    details: dict = {}

    try:
        validate_route_counts(allocation_counts, label="allocation_counts")
        if sum(allocation_counts.values()) != config.vehicle_count:
            raise ValueError("Allocation total must equal vehicle_count")
    except (ValueError, TypeError) as error:
        result.status = "invalid_input"
        result.warnings.append(str(error))
        return result, details

    over_capacity = capacity_warnings(config, allocation_counts)
    if enforce_capacity:
        try:
            validate_allocation(config, allocation_counts)
        except ValueError as error:
            result.status = "infeasible"
            result.warnings.append(str(error))
            return result, details
    else:
        result.warnings.extend(over_capacity)

    network = Path(network_path).resolve()
    if not network.is_file():
        result.status = "invalid_input"
        result.warnings.append(f"Network file not found: {network}")
        return result, details
    if max_simulation_s <= config.departure_window_s:
        result.status = "invalid_input"
        result.warnings.append("Simulation limit must exceed departure window")
        return result, details

    mapping = mapping or load_mapping()
    gate_edges = {r: mapping["gates"][r]["approach_edge"] for r in ROUTE_IDS}

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(output_dir) if output_dir is not None else Path(tmp)
        folder.mkdir(parents=True, exist_ok=True)
        stem = f"{config.scenario_id}_{result.run_id[:8]}" if output_dir is None else config.scenario_id
        route_file = write_route_file(config, allocation_counts, seed,
                                      folder / f"{stem}.rou.xml", mapping)
        tripinfo_file = folder / f"{stem}_tripinfo.xml"
        command = [
            checkBinary("sumo"), "-n", str(network), "-r", str(route_file),
            "--seed", str(seed), "--step-length", "1",
            "--tripinfo-output", str(tripinfo_file),
            "--tripinfo-output.write-unfinished", "true",
            "--no-step-log", "true", "--time-to-teleport", "-1",
            "--collision.action", "warn", "--duration-log.disable", "true",
            "--no-warnings", "true",
        ]

        label = f"stadium-{result.run_id}"
        queue_samples: list[int] = []
        gate_queue: dict[str, list[int]] = {r: [] for r in ROUTE_IDS}
        teleported = collisions = 0
        clearance = 0.0
        connection = None
        try:
            traci.start(command, label=label)
            connection = traci.getConnection(label)
            edges = [e for e in connection.edge.getIDList() if not e.startswith(":")]
            missing = {e for p in mapping["routes"].values() for s in p.values()
                       for e in s.split()} - set(edges)
            if missing:
                raise ValueError(f"Route mapping contains unknown edges: {sorted(missing)}")
            while connection.simulation.getMinExpectedNumber() > 0:
                if connection.simulation.getTime() >= max_simulation_s:
                    result.warnings.append(
                        f"Stopped at max_simulation_s={max_simulation_s} with vehicles remaining")
                    break
                connection.simulationStep()
                sim = connection.simulation
                result.departed_vehicles += sim.getDepartedNumber()
                arrived = sim.getArrivedNumber()
                result.completed_vehicles += arrived
                if arrived:
                    clearance = sim.getTime()
                teleported += sim.getStartingTeleportNumber()
                collisions += sim.getCollidingVehiclesNumber()
                halting = {e: connection.edge.getLastStepHaltingNumber(e) for e in edges}
                queue_samples.append(sum(halting.values()))
                for r, e in gate_edges.items():
                    gate_queue[r].append(halting[e])
        except Exception as error:  # SUMO/TraCI failure
            result.status = "simulation_failed"
            result.warnings.append(f"SUMO/TraCI error: {error}")
            return result, details
        finally:
            if connection is not None:
                try:
                    connection.close()
                except Exception:
                    pass

        details = {
            "network_version": config.network_version,
            "teleports": teleported,
            "collisions": collisions,
            "simulated_until_s": len(queue_samples),
            "max_queue_vehicles": max(queue_samples, default=0),
            "gate_queue_mean": {r: round(mean(v), 3) if v else 0.0 for r, v in gate_queue.items()},
            "gate_queue_max": {r: max(v, default=0) for r, v in gate_queue.items()},
        }
        if output_dir is not None:
            details["route_file"] = route_file.name
            details["tripinfo_file"] = tripinfo_file.name

        if result.completed_vehicles != config.vehicle_count or \
                result.departed_vehicles != config.vehicle_count:
            result.status = "incomplete"
            result.warnings.append(
                f"Not all assigned vehicles completed trips "
                f"(departed {result.departed_vehicles}, completed {result.completed_vehicles}, "
                f"assigned {config.vehicle_count})")
            return result, details
        if teleported or collisions:
            result.status = "simulation_failed"
            result.warnings.append(
                f"Teleportation or collision detected (teleports={teleported}, "
                f"collisions={collisions})")
            return result, details
        if not tripinfo_file.is_file():
            result.warnings.append("SUMO tripinfo output is missing")
            return result, details

        trips = ET.parse(tripinfo_file).getroot().findall("tripinfo")
        if len(trips) != config.vehicle_count or any(float(t.get("arrival")) < 0 for t in trips):
            result.status = "incomplete"
            result.warnings.append("Tripinfo record count mismatch or unfinished trips")
            return result, details

        result.average_delay_s = mean(float(t.get("timeLoss")) for t in trips)
        result.average_travel_time_s = mean(float(t.get("duration")) for t in trips)
        result.clearance_time_s = clearance
        result.mean_queue_vehicles = mean(queue_samples) if queue_samples else 0.0
        result.status = "success"

        # Supplementary per-gate / per-lot evidence (not part of the shared schema).
        by_gate: dict[str, list] = {r: [] for r in ROUTE_IDS}
        by_lot: dict[str, list] = {lot: [] for lot in LOTS}
        for t in trips:
            # Lane ids look like "P1_aisle_0" (departure) and "R1_exit_0" (arrival).
            lot = t.get("departLane", "").split("_")[0]
            gate = t.get("arrivalLane", "").split("_")[0]
            if gate in by_gate:
                by_gate[gate].append(t)
            if lot in by_lot:
                by_lot[lot].append(t)

        def summary(group):
            if not group:
                return {"vehicles": 0}
            return {
                "vehicles": len(group),
                "average_delay_s": round(mean(float(t.get("timeLoss")) for t in group), 3),
                "average_travel_time_s": round(mean(float(t.get("duration")) for t in group), 3),
                "last_arrival_s": max(float(t.get("arrival")) for t in group),
            }

        details["per_gate"] = {r: summary(v) for r, v in by_gate.items()}
        details["per_lot"] = {lot: summary(v) for lot, v in by_lot.items()}
        details["mean_depart_delay_s"] = round(mean(float(t.get("departDelay")) for t in trips), 3)
        details["max_depart_delay_s"] = max(float(t.get("departDelay")) for t in trips)
        details["mean_waiting_time_s"] = round(mean(float(t.get("waitingTime")) for t in trips), 3)
        details["last_departure_s"] = max(float(t.get("depart")) for t in trips)
        if details["max_depart_delay_s"] > 60:
            result.warnings.append(
                f"Insertion backlog in parking lots: max departDelay "
                f"{details['max_depart_delay_s']:.0f} s (not included in timeLoss)")
    return result, details


# --------------------------------------------------------------------------
# Student 2 integration
# --------------------------------------------------------------------------
def evaluate_candidate(config: SimulationConfig, allocation_counts: dict[str, int], seed: int, *,
                       max_simulation_s: int = DEFAULT_MAX_SIMULATION_S,
                       network_path: str | Path = NETWORK_FILE) -> SimulationResult:
    """SUMO-backed evaluator with the shared ``evaluate_candidate`` signature."""
    result, _ = run_simulation(config, allocation_counts, seed, enforce_capacity=True,
                               max_simulation_s=max_simulation_s, network_path=network_path)
    return result


def create_stadium_evaluator(max_simulation_s: int = DEFAULT_MAX_SIMULATION_S,
                             network_path: str | Path = NETWORK_FILE):
    """Evaluator for ``optimization.hill_climbing.hill_climbing`` on the stadium network."""
    load_mapping()  # fail fast if network assets are missing
    return partial(evaluate_candidate, max_simulation_s=max_simulation_s,
                   network_path=network_path)
