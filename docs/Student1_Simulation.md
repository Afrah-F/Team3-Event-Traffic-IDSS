# Student 1 — SUMO Network, Demand and Baseline

## Status

Stadium network, demand generation, gate calibration and baseline runs are done
and validated on `feature/simulation`. **Not yet team-approved**: the network
version and the assumptions below need review.

Environment: Python 3.14, SUMO / TraCI / sumolib 1.28.0.

## Network (`stadium-4lot-8gate-v1`, file `simulation/network.net.xml`)

![High scenario at t = 1500 s](../results/simulation_baseline/traffic_high_t1500.png)

| Element | Model |
|---|---|
| Stadium | Visual polygons at the origin (bowl, stands, pitch with markings) |
| Parking P1–P4 | 4 lots between the stadium and the ring (at 22.5°, 112.5°, 202.5° and 292.5°). Each lot has a 2-lane aisle where vehicles depart (`P*_aisle`, 20 km/h) and a 2-lane exit connector (`P*_exit`) to its own ring junction. Stall markings are drawn. |
| Ring road | Two-way, 2 lanes per direction, 50 km/h, radius 300 m, priority junctions |
| Exit routes R1–R8 | One outward spoke every 45° (R1 east, counter-clockwise to R8 south-east). Each spoke has a 150 m single-lane approach (`R*_approach`, 30 km/h), a signalized gate (`gate_R*`) and a 120 m exit road (`R*_exit`). |
| Routing | Fastest path from every lot to every gate (4 × 8 = 32 paths) in `route_mapping.json`. Every lot can reach every gate in both ring directions. |

Coordinates are not normalized (`--offset.disable-normalization`), so
`stadium.add.xml` uses the same frame as the network. The network was built
with a script (`build_network.py` → netconvert) instead of by hand in netedit,
so it can be rebuilt reproducibly. It still opens in netedit:
`netedit -s simulation/network.net.xml`.

## Gate capacity calibration

`config/scenarios.json` sets `route_capacity` per 1800 s window: R1 = 300,
R2–R8 = 250. Each gate is a fixed-time signal with a 60 s cycle and 3 s yellow,
and the green time controls throughput. `calibrate_gates.py` measures saturated
discharge in SUMO for green times of 6–30 s. Because all gates have the same
geometry, it picks the green time from the mean curve of the eight gates.

| Gate | Target | Green | Measured (veh / 1800 s) |
|---|---|---|---|
| R1 | 300 | 24 s | 306 |
| R2–R8 | 250 | 20 s | 253–261 |

The 1 s simulation step limits resolution to about 12–14 vehicles per window
for each second of green. Full curve: `simulation/gate_calibration.json`.

## Demand assumptions

- Vehicle counts (400 / 800 / 1200), the baseline weights, the 1800 s window and
  seed 42 are read unchanged from `config/scenarios.json`.
- Counts per gate come from the weights by largest remainder. The original
  baseline is kept unchanged for comparison; high scenario: R1 360, R2 180,
  R3 144, R4 132, R5 120, R6 108, R7 84, R8 72.
- Vehicle order is the gate list shuffled with `random.Random(seed)`, the same
  method as Student 2's `generate_route_file`. A test checks that the order and
  departure times match exactly. Vehicle *k* departs at *k* · 1800 / N.
- Vehicle *k* departs from lot `P[(k mod 4) + 1]`. This means all four lots
  hold the same number of vehicles, and a vehicle's lot does not depend on its
  assigned gate.
- Vehicle type: SUMO default passenger car (Krauss model, σ = 0.5), written out
  explicitly in `stadium_sim.VTYPE`.
- Post-event outbound traffic only: no inbound or background traffic, and no
  pedestrians.
- **Demand above capacity.** The baseline is still simulated, with a warning
  (high scenario: R1 360 > 300). The optimization evaluator returns
  `infeasible` without simulating, as Student 2's does. Total capacity (2050)
  is above every scenario's demand.

## Metric definitions

| Field | Definition |
|---|---|
| `average_delay_s` | Mean tripinfo `timeLoss` (shared definition; does **not** include `departDelay`) |
| `average_travel_time_s` | Mean tripinfo `duration` |
| `clearance_time_s` | Time of the last arrival. Release is at t = 0, and the last departure is at about 1798 s. |
| `mean_queue_vehicles` | Mean, over 1 s steps, of halting vehicles (speed < 0.1 m/s) summed over all non-internal edges |

Supplementary metrics (outside the shared schema; in `baseline_results.json`
under `details`, and the CSV):

- `mean_depart_delay_s` / `max_depart_delay_s`: wait in the parking lot before
  a vehicle can enter the network.
- `max_queue_vehicles`.
- Per-gate queue mean and max.
- Per-gate and per-lot delay, travel time and last arrival.

Run status follows Student 2's rules: `incomplete` if any vehicle did not
depart or arrive, and `simulation_failed` on any teleport or collision.
Teleporting is disabled (`time-to-teleport = -1`).

## Baseline results (real SUMO, seed 42)

| Scenario | Completed | Avg delay (s) | Avg travel (s) | Clearance (s) | Mean queue (veh) | Max queue | departDelay mean / max (s) | Teleports / collisions |
|---|---|---|---|---|---|---|---|---|
| low | 400/400 | 24.22 | 104.62 | 1933 | 2.31 | 12 | 0.25 / 0.5 | 0 / 0 |
| medium | 800/800 | 30.52 | 112.58 | 1935 | 5.79 | 25 | 0.38 / 0.75 | 0 / 0 |
| high | 1200/1200 | 89.50 | 171.89 | 2252 | 31.13 | 93 | 2.55 / 152 | 0 / 0 |

- Results are the same on repeated runs. SUMO's own `--duration-log.statistics`
  report gives the same TimeLoss and Duration values.
- **High scenario.** R1 is over capacity, so its approach queue overflows onto
  the ring and blocks the P1 exit next to it. Vehicles leaving P1 wait up to
  152 s to enter the network, and through traffic to R6–R8 is also delayed.
  R1 vehicles average 186 s of delay, against 35–67 s on the other gates.
- Raw evidence in `results/simulation_baseline/`:
  - `*_tripinfo.xml`
  - `baseline_results.json`, with run metadata and per-gate/per-lot details
  - `baseline_results.csv`
  - two screenshots

  The route files that were run are the committed `simulation/<scenario>.rou.xml`.
  `baseline.py` checks that each run's route file is byte-identical to the
  committed one before dropping its copy, and records `route_file_verified_identical`.

## How to run (from the repository root)

```
python simulation/calibrate_gates.py   # optional, about 7 min; writes gate_calibration.json
python simulation/build_network.py     # network.net.xml, visuals, route_mapping.json
python simulation/generate_demand.py   # <scenario>.rou.xml/.sumocfg, routes.rou.xml, simulation.sumocfg
python simulation/baseline.py          # headless baselines -> results/simulation_baseline/
python -m unittest tests.test_simulation -v
sumo-gui -c simulation/simulation.sumocfg   # loads stadium.add.xml + gui-settings.xml
```

## Integration with Student 2

### Why there is a separate evaluator

Student 2's `create_evaluator(network_path, route_edges)` maps each route to one
edge path, so every vehicle on a route would start from the same place. The
stadium network has four parking origins. `simulation/stadium_sim.py` therefore
provides `evaluate_candidate` / `create_stadium_evaluator()`, which match the
`Evaluator` type that `hill_climbing` expects:

- Same signature: `(config, allocation_counts, seed) -> SimulationResult`.
- Same pre-checks: `validate_allocation`. An over-capacity allocation returns
  `infeasible` without simulating.
- Same vehicle order and departure times as `generate_route_file`. A test
  checks this.
- Same metrics: timeLoss, duration, last arrival time, and mean halting
  vehicles.
- Same status rules: teleports and collisions are not allowed, and the run is
  `incomplete` unless every vehicle departs and arrives.

No file in `optimization/` was changed.

### Usage

```python
import sys; sys.path.insert(0, "simulation")
import stadium_sim as sim
from optimization.hill_climbing import hill_climbing
from optimization.export_results import export_results

config = sim.scenario_config("high")            # values come from config/scenarios.json
result = hill_climbing(config, sim.create_stadium_evaluator())
#   initial_allocation=None -> create_initial_allocation(config) (capacity-proportional, feasible)
export_results(result, "results/optimization_high",
               network_version=config.network_version,
               data_source="REAL SUMO - stadium network")
```

- **Baseline for comparison.** Read `results/simulation_baseline/baseline_results.json`,
  or run `sim.run_simulation(config, baseline, seed, enforce_capacity=False)`.
  Use `sim.baseline_allocation(n, weights)` to build the original baseline
  allocation.
- **High scenario start point.** The baseline is infeasible here (R1 360 > 300),
  so do not pass it as `initial_allocation`. Use the default feasible start.
  This was tested: from R1 176, R2 147, R3 147, R4–R8 146, six evaluations all
  succeeded, and the best had 35.00 s average delay against 35.37 s at the
  start. That was a tiny test budget, not a final optimization.
- **Run time.** About 7 s per evaluation (low 3 s, high 10 s). The default
  budget of 200 evaluations takes about 20–35 minutes per scenario.
- **Supplementary metrics.** Per-gate and per-lot results, gate queues and
  `departDelay` come from `sim.run_simulation(...)[1]`. They are not part of
  the shared `SimulationResult`.

## Deliverables checklist (task distribution plan, section 4)

| Required | Provided |
|---|---|
| `simulation/network.net.xml` | ✔ (sources: `stadium.nod/edg/tll.xml`; visuals: `stadium.add.xml`) |
| `simulation/simulation.sumocfg` | ✔ medium scenario; plus `low/medium/high.sumocfg` |
| `simulation/routes.rou.xml` (generated) | ✔ medium baseline; plus `low/medium/high.rou.xml` |
| `simulation/generate_demand.py` | ✔ |
| `simulation/baseline.py` | ✔ uneven baseline taken from the shared weights; no hard-coded outputs |
| Screenshot of network with labeled routes | ✔ `results/simulation_baseline/network_overview_medium_t300.png` |
| Screenshot of traffic flow | ✔ `results/simulation_baseline/traffic_high_t1500.png` |
| Baseline CSV/JSON with seed and run metadata | ✔ `baseline_results.csv/json` (seed, run_id, network version, SUMO version, git commit, timestamp) |
| Headless baseline, tripinfo and queue metrics exported | ✔ `*_tripinfo.xml`; queue values in the JSON |
| SUMO version recorded | ✔ 1.28.0 (also stored in each run's metadata) |
| Eight connected routes, no disconnected trips | ✔ all 32 lot→gate paths checked edge by edge (`tests/test_simulation.py`) |
| All vehicles accounted for; failed and incomplete states visible | ✔ departed and completed counts; `status` and `warnings` |
| Capacity assumptions and demand above capacity documented | ✔ sections above |
| Exception: built with netconvert, not by hand in netedit | Reproducible script; the network opens in netedit |

## Open issues and items needing approval

1. `config/scenarios.json` still says `network_version: "draft-network-v0"`.
   Results record `stadium-4lot-8gate-v1`. Updating the shared file needs team
   approval.
2. The high baseline breaks R1's capacity (360 > 300). It is kept unchanged
   for comparison but cannot be a Hill Climbing start point (see the
   integration section).
3. `average_delay_s` is the shared definition (SUMO timeLoss), which leaves out
   parking-lot insertion delay. `departDelay` is reported separately (high:
   mean 2.5 s, max 152 s, all from P1). An allocation that pushes queues into
   the lots could look better on timeLoss than it really is, so the dashboard
   and Knowledge Base should show `departDelay` alongside.
4. Gate capacities are calibrated to the configured assumptions, not to
   measured field data. Lot positions and the equal lot occupancy are also
   assumptions.
5. The baseline screenshots are still images, not a recording. They were
   captured before the network file was renamed; the network itself is
   unchanged.
6. Automated sumo-gui snapshots can hang when the view delay is 0. Interactive
   use is not affected.
