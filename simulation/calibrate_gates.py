"""Calibrate exit-gate green times against the shared route capacities.

``config/scenarios.json`` defines ``route_capacity`` as the maximum number of
vehicles per route during ``departure_window_s``.  Each gate is a fixed-time
signal (cycle 60 s, yellow 3 s); its physical discharge capacity is set by the
green time.  This script measures - in SUMO, on the real gate geometry - how
many vehicles a saturated gate discharges per window for a grid of green
times and picks, per gate, the green time whose measured capacity is closest
to the configured capacity.

Saturation test: a flow of 3000 veh/h (above single-lane saturation) is
inserted at the start of every gate approach edge, so each gate always has a
queue.  Vehicles arriving at the end of the exit edge during
[WARMUP_S, WARMUP_S + window) are counted.  All eight gates are tested in the
same run with the same green time (they do not interact: vehicles enter at the
approach and leave via the exit).  The gates share identical geometry, so the
green time is chosen from the mean saturation curve over the eight gates (this
avoids fitting per-gate stochastic noise); a final verification run reports
the measured capacity of every gate with its chosen green time.

Writes simulation/gate_calibration.json.  Re-run build_network.py afterwards.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from statistics import mean

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import build_network as bn  # noqa: E402
import stadium_sim as sim  # noqa: E402

WARMUP_S = 600
INFLOW_VEH_H = 3000
GREEN_GRID = [float(g) for g in range(6, 31)]   # 1 s steps: SUMO runs with 1 s steps,
#                                                so sub-second greens are not resolved


def measure(plan: dict[str, dict], window_s: float, seed: int, folder: Path) -> dict[str, int]:
    from sumolib import checkBinary

    tll = folder / "calib.tll.xml"
    net = folder / "calib.net.xml"
    bn.write_tll(plan, tll)
    bn.run_netconvert(tll, net)

    end = WARMUP_S + window_s + 120
    routes = ET.Element("routes")
    ET.SubElement(routes, "vType", sim.VTYPE)
    for route in bn.GATES:
        ET.SubElement(routes, "route", id=f"cal_{route}", edges=f"{route}_approach {route}_exit")
    flows = [ET.Element("flow", id=f"sat_{route}", type=sim.VTYPE["id"], route=f"cal_{route}",
                        begin="0", end=f"{end:g}", vehsPerHour=str(INFLOW_VEH_H),
                        departLane="best", departSpeed="max") for route in bn.GATES]
    routes.extend(flows)
    rou = folder / "calib.rou.xml"
    ET.ElementTree(routes).write(rou, encoding="utf-8", xml_declaration=True)
    tripinfo = folder / "calib_tripinfo.xml"
    subprocess.run([checkBinary("sumo"), "-n", str(net), "-r", str(rou), "--seed", str(seed),
                    "--step-length", "1", "--end", f"{end:g}", "--time-to-teleport", "-1",
                    "--tripinfo-output", str(tripinfo), "--no-step-log", "true",
                    "--no-warnings", "true", "--duration-log.disable", "true"], check=True)
    counts = {route: 0 for route in bn.GATES}
    for trip in ET.parse(tripinfo).getroot().iter("tripinfo"):
        if WARMUP_S <= float(trip.get("arrival")) < WARMUP_S + window_s:
            counts[trip.get("id").split(".")[0].removeprefix("sat_")] += 1
    return counts


def main() -> None:
    shared = sim.load_scenarios()
    capacity = shared["route_capacity"]
    window = float(shared["departure_window_s"])
    seed = int(shared["seed"])

    curve: dict[float, dict[str, int]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for green in GREEN_GRID:
            plan = {r: {"green_s": green} for r in bn.GATES}
            curve[green] = measure(plan, window, seed, folder)
            print(f"green {green:5.1f} s -> mean {mean(curve[green].values()):6.1f} veh/window "
                  f"(min {min(curve[green].values())}, max {max(curve[green].values())})")

        chosen = {}
        for route in bn.GATES:
            target = capacity[route]
            best = min(GREEN_GRID, key=lambda g: (abs(mean(curve[g].values()) - target), g))
            chosen[route] = best

        # Verification run with the final, gate-specific plan.
        final_plan = {r: {"green_s": chosen[r]} for r in bn.GATES}
        verified = measure(final_plan, window, seed, folder)

    gates = {}
    for route in bn.GATES:
        gates[route] = {
            "target_vehicles_per_window": capacity[route],
            "green_s": chosen[route],
            "yellow_s": bn.GATE_YELLOW_S,
            "cycle_s": bn.GATE_CYCLE_S,
            "measured_vehicles_per_window": verified[route],
            "measured_vehicles_per_hour": round(verified[route] * 3600 / window, 1),
            "relative_error": round((verified[route] - capacity[route]) / capacity[route], 4),
        }
        print(f"{route}: target {capacity[route]} -> green {chosen[route]} s, "
              f"measured {verified[route]} veh/{window:g} s")

    output = {
        "description": "Gate green times calibrated in SUMO so that saturated gate discharge "
                       "per departure window matches config/scenarios.json route_capacity.",
        "method": {
            "test": "saturated single-lane gate approach, inflow "
                    f"{INFLOW_VEH_H} veh/h inserted at the approach start",
            "count": f"arrivals at the end of the exit edge in [{WARMUP_S}, {WARMUP_S + window:g}) s",
            "green_grid_s": [GREEN_GRID[0], GREEN_GRID[-1], 1.0],
            "seed": seed,
            "window_s": window,
            "vehicle_type": sim.VTYPE,
        },
        "saturation_curve_mean_vehicles_per_window": {
            f"{g:g}": round(mean(c.values()), 2) for g, c in curve.items()},
        "gates": gates,
    }
    (BASE / "gate_calibration.json").write_text(json.dumps(output, indent=4), encoding="utf-8")
    print("Wrote gate_calibration.json - now re-run build_network.py")


if __name__ == "__main__":
    main()
