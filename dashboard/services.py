"""Data loading, validation, live runs and exports for the IDSS dashboard.

No Streamlit code lives here, so everything can be unit-tested.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shared.schema import ROUTE_IDS, SimulationConfig, SimulationResult  # noqa: E402

SCENARIOS = ("low", "medium", "high")
MAX_EVALUATIONS = 15
LIVE_DIR = ROOT / "live_runs"  # git-ignored; never overwrites committed pilot results
SAVED_LABEL = "Recorded pilot results (saved, not live)"
LIVE_LABEL = "Live run (executed in SUMO from this dashboard)"
METRICS = [  # key, label, unit, lower_is_better
    ("average_delay_s", "Average delay", "s", True),
    ("average_travel_time_s", "Average travel time", "s", True),
    ("clearance_time_s", "Clearance time", "s", True),
    ("mean_queue_vehicles", "Mean queue", "veh", True),
    ("completed_vehicles", "Completed vehicles", "veh", False),
]


class DashboardDataError(Exception):
    """Raised for missing / inconsistent / invalid data. Shown to the user."""


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def pct_change(before, after):
    if before in (None, 0) or after is None:
        return None
    return (after - before) / before * 100.0


def saved_folder(scenario: str) -> Path:
    return ROOT / "results" / f"stadium_optimization_{scenario}"


def file_version(scenario: str) -> float:
    """Newest modification time of the saved files (used as a cache key)."""
    folder = saved_folder(scenario)
    if not folder.is_dir():
        return 0.0
    return max((p.stat().st_mtime for p in folder.glob("*") if p.is_file()), default=0.0)


def route_colors() -> dict[str, str]:
    """R1..R8 colours and compass directions from simulation/route_mapping.json."""
    path = ROOT / "simulation" / "route_mapping.json"
    if not path.is_file():
        raise DashboardDataError(f"Missing file: {path.relative_to(ROOT)}")
    mapping = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for route, gate in mapping["gates"].items():
        r, g, b = (int(x) for x in gate["color"].split(","))
        out[route] = {"color": f"rgb({r},{g},{b})", "direction": gate["direction"]}
    return out


def capacity_issues(config: SimulationConfig, allocation: dict) -> list[str]:
    issues = []
    total = sum(allocation.values())
    if total != config.vehicle_count:
        issues.append(f"Counts sum to {total}, but demand is {config.vehicle_count}.")
    for r in ROUTE_IDS:
        if allocation[r] > config.route_capacity[r]:
            issues.append(f"{r}: {allocation[r]} assigned vs modeled capacity {config.route_capacity[r]}.")
    return issues


def _read_json(path: Path):
    if not path.is_file():
        raise DashboardDataError(
            f"Missing file: {path.relative_to(ROOT)}. "
            "Run `git merge origin/main` or ask the integration owner for the results.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise DashboardDataError(f"{path.relative_to(ROOT)} is not valid JSON: {error}") from error


# ----------------------------------------------------------------------------
# Saved results
# ----------------------------------------------------------------------------
def load_saved_run(scenario: str) -> dict:
    """Load and validate one saved scenario. Never falls back to another folder."""
    if scenario not in SCENARIOS:
        raise DashboardDataError(f"Unknown scenario '{scenario}'.")
    folder = saved_folder(scenario)
    if not folder.is_dir():
        raise DashboardDataError(f"Results folder not found: {folder.relative_to(ROOT)}")

    comparison = _read_json(folder / "comparison.json")
    results = _read_json(folder / "optimization_results.json")
    knowledge = _read_json(folder / "knowledge_results.json")
    csv_path = folder / "alternatives.csv"
    if not csv_path.is_file():
        raise DashboardDataError(f"Missing file: {csv_path.relative_to(ROOT)}")
    table = pd.read_csv(csv_path)
    trace_path = folder / "search_trace.json"
    trace = json.loads(trace_path.read_text(encoding="utf-8")) if trace_path.is_file() else []

    shared = _read_json(ROOT / "config" / "scenarios.json")
    mapping = _read_json(ROOT / "simulation" / "route_mapping.json")
    base, opt = comparison["baseline"], comparison["optimized"]

    problems = []
    expected = shared["scenarios"][scenario]["vehicle_count"]
    if knowledge.get("scenario") != scenario:
        problems.append("knowledge_results.json belongs to a different scenario")
    for name, run in (("baseline", base), ("optimized", opt)):
        if run["scenario_id"] != scenario:
            problems.append(f"{name} scenario is {run['scenario_id']}")
        if run["seed"] != shared["seed"]:
            problems.append(f"{name} seed {run['seed']} differs from config seed {shared['seed']}")
        if sum(run["allocation_counts"].values()) != expected or run["departed_vehicles"] != expected:
            problems.append(f"{name} vehicle total differs from the configured {expected}")
        if run["status"] != "success":
            problems.append(f"{name} run status is {run['status']}")
    versions = {results["network_version"], knowledge["network_version"],
                comparison["baseline_details"]["network_version"], mapping["network_version"]}
    if len(versions) != 1:
        problems.append(f"network versions disagree: {sorted(versions)}")
    ids_json = {a["alternative_id"] for a in results["alternatives"]}
    ids_know = {a["alternative_id"] for a in knowledge["alternatives"]}
    ids_csv = set(table["alternative_id"])
    if not (ids_json == ids_know == ids_csv):
        problems.append("alternative IDs differ between JSON, knowledge and CSV files")
    if problems:
        raise DashboardDataError("Saved results are inconsistent: " + "; ".join(problems))

    config = SimulationConfig(
        scenario_id=scenario, vehicle_count=expected,
        route_capacity=dict(shared["route_capacity"]),
        departure_window_s=shared["departure_window_s"], seed=shared["seed"],
        network_version=mapping["network_version"])

    from knowledge.explain import explain_recommendation
    alternatives = []
    for item in knowledge["alternatives"]:
        alternatives.append({
            "alternative_id": item["alternative_id"],
            "is_recommended": bool(item["is_recommended"]),
            "simulation": item["simulation"],
            "inference": item["inference"],
            "explanation": explain_recommendation(SimulationResult(**base), SimulationResult(**item["simulation"])),
        })
    return {
        "source": "saved", "label": SAVED_LABEL, "key": f"saved:{scenario}",
        "scenario": scenario, "seed": config.seed, "network_version": config.network_version,
        "vehicle_count": config.vehicle_count, "config": config,
        "baseline": base, "baseline_details": comparison["baseline_details"],
        "baseline_inference": knowledge["baseline_inference"],
        "optimized": opt, "optimized_details": comparison["optimized_details"],
        "delay_reduction_pct": comparison["delay_reduction_pct"],
        "alternatives": alternatives, "trace": trace,
        "evaluations": results["evaluations"], "iterations": results["iterations"],
        "stop_reason": results["stop_reason"], "data_source": results["data_source"],
        "recommended_explanation": explain_recommendation(SimulationResult(**base), SimulationResult(**opt)),
        "folder": folder.relative_to(ROOT).as_posix(),
    }


def all_saved_summary() -> pd.DataFrame:
    rows = []
    for s in SCENARIOS:
        try:
            run = load_saved_run(s)
        except DashboardDataError:
            continue
        b, o = run["baseline"], run["optimized"]
        rows.append({
            "Scenario": s, "Demand": run["vehicle_count"],
            "Delay before (s)": b["average_delay_s"], "Delay after (s)": o["average_delay_s"],
            "Delay change (%)": pct_change(b["average_delay_s"], o["average_delay_s"]),
            "Clearance before (s)": b["clearance_time_s"], "Clearance after (s)": o["clearance_time_s"],
            "Queue before": b["mean_queue_vehicles"], "Queue after": o["mean_queue_vehicles"],
        })
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Tables
# ----------------------------------------------------------------------------
def alternatives_table(run: dict) -> pd.DataFrame:
    rows = []
    for alt in run["alternatives"]:
        sim, inf = alt["simulation"], alt["inference"]
        row = {
            "ID": alt["alternative_id"],
            "Recommended": alt["is_recommended"],
            "Decision": inf["decision"],
            "Delay (s)": sim["average_delay_s"],
            "Clearance (s)": sim["clearance_time_s"],
            "Travel time (s)": sim["average_travel_time_s"],
            "Mean queue": sim["mean_queue_vehicles"],
            "Status": sim["status"],
        }
        for r in ROUTE_IDS:
            row[r] = sim["allocation_counts"][r]
        row["Capacity issues"] = len(capacity_issues(run["config"], sim["allocation_counts"]))
        rows.append(row)
    return pd.DataFrame(rows)


def find_alternative(run: dict, alt_id: str) -> dict:
    for alt in run["alternatives"]:
        if alt["alternative_id"] == alt_id:
            return alt
    raise DashboardDataError(f"Alternative {alt_id} not found in the active run.")


def is_selectable(alt: dict) -> bool:
    """Only accepted, successful candidates may be chosen. Acceptance is not a safety guarantee."""
    return alt["inference"]["decision"] == "accept" and alt["simulation"]["status"] == "success"


def risk_for(run: dict, alt: dict) -> dict:
    from knowledge.risk import analyze_risk
    try:
        return analyze_risk(run["config"], alt["simulation"]["allocation_counts"])
    except ValueError as error:
        return {"error": str(error), "cases": []}


# ----------------------------------------------------------------------------
# Live simulation / optimization (needs SUMO)
# ----------------------------------------------------------------------------
def sumo_available() -> tuple[bool, str]:
    try:
        import traci  # noqa: F401
        import sumolib  # noqa: F401
    except ImportError as error:
        return False, f"Python package missing ({error.name}). Run: python -m pip install -r optimization/requirements.txt"
    try:
        from sumolib import checkBinary
        checkBinary("sumo")
    except Exception:
        return False, "SUMO is not installed or SUMO_HOME / PATH is not set (try `sumo --version`)."
    return True, "SUMO is available."


def build_config(scenario: str, seed: int, custom_vehicles: int | None, vehicle_speed_kmh: float = 119.988) -> SimulationConfig:
    """Config from the shared scenario file; custom demand uses scenario_id='custom'."""
    from simulation import stadium_sim as sim
    if type(seed) is not int or seed < 0:
        raise DashboardDataError("Seed must be a non-negative whole number.")
    shared = sim.load_scenarios()
    mapping = sim.load_mapping()
    capacity = dict(shared["route_capacity"])
    if custom_vehicles:
        if custom_vehicles <= 0:
            raise DashboardDataError("Vehicle count must be positive.")
        if custom_vehicles > sum(capacity.values()):
            raise DashboardDataError(
                f"{custom_vehicles} vehicles exceed the total modeled route capacity "
                f"({sum(capacity.values())}). Choose a smaller number.")
        scenario_id, count = "custom", custom_vehicles
    else:
        if scenario not in SCENARIOS:
            raise DashboardDataError(f"Unknown scenario '{scenario}'.")
        scenario_id, count = scenario, shared["scenarios"][scenario]["vehicle_count"]
    return SimulationConfig(
        scenario_id=scenario_id, vehicle_count=count, route_capacity=capacity,
        departure_window_s=shared["departure_window_s"], seed=seed,
        network_version=mapping["network_version"], vehicle_speed_kmh=vehicle_speed_kmh)


def new_run_folder(config: SimulationConfig) -> Path:
    folder = LIVE_DIR / f"{time.strftime('%Y%m%d_%H%M%S')}_{config.scenario_id}_{uuid.uuid4().hex[:6]}"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def run_live_baseline(config: SimulationConfig, folder: Path | None = None) -> dict:
    """Run the baseline only. Returns result, details and the knowledge decision."""
    from simulation import stadium_sim as sim
    from knowledge.inference import evaluate_facts
    weights = sim.load_scenarios()["baseline_route_weights"]
    allocation = sim.baseline_allocation(config.vehicle_count, weights)
    result, details = sim.run_simulation(
        config, allocation, config.seed, enforce_capacity=False,
        output_dir=(folder / "baseline") if folder else None)
    if result.status != "success":
        raise DashboardDataError(f"Baseline simulation {result.status}: {'; '.join(result.warnings)}")
    if result.completed_vehicles != config.vehicle_count:
        raise DashboardDataError("Baseline did not complete all vehicles.")
    return {"allocation": allocation, "result": result, "details": details,
            "inference": evaluate_facts(config, allocation, result)}


def run_live_optimization(config: SimulationConfig, baseline: dict, folder: Path,
                          on_evaluation=None) -> dict:
    """Hill Climbing with real SUMO evaluations, then a verification run of the winner."""
    from simulation import stadium_sim as sim
    from optimization.hill_climbing import hill_climbing
    from optimization.constraints import is_feasible
    from knowledge.inference import evaluate_facts
    from knowledge.explain import explain_recommendation

    allocation = baseline["allocation"]
    base_eval = sim.create_stadium_evaluator()
    counter = {"n": 0}

    def evaluator(cfg, alloc, seed):
        result = base_eval(cfg, alloc, seed)
        counter["n"] += 1
        if on_evaluation:
            on_evaluation(counter["n"], alloc, result)
        return result

    found = hill_climbing(
        config=config, evaluator=evaluator,
        initial_allocation=allocation if is_feasible(config, allocation) else None,
        step_size=max(1, round(config.vehicle_count * 0.05)),
        max_iterations=5, max_evaluations=MAX_EVALUATIONS)

    best_alloc = found.best_allocation
    verified, opt_details = sim.run_simulation(
        config, best_alloc, config.seed, enforce_capacity=True, output_dir=folder / "optimized")
    if verified.status != "success":
        raise DashboardDataError(f"Verification of the best plan failed: {verified.status}")

    if verified.completed_vehicles != config.vehicle_count:
        raise DashboardDataError(
            "Optimized simulation did not complete all vehicles."
        )

    if not is_feasible(config, best_alloc):
        raise DashboardDataError(
            "Recommended allocation violates modeled constraints."
        )

    alternatives = []
    for index, alt in enumerate(found.alternatives, start=1):
        is_best = alt.allocation_counts == best_alloc
        alternatives.append({
            "alternative_id": f"Option_{index}", "is_recommended": is_best,
            "simulation": alt.to_dict(),
            "inference": evaluate_facts(config, alt.allocation_counts, alt),
            "explanation": explain_recommendation(baseline["result"], alt),
        })
    return {
        "source": "live", "label": LIVE_LABEL, "key": f"live:{folder.name}",
        "scenario": config.scenario_id, "seed": config.seed,
        "network_version": config.network_version, "vehicle_count": config.vehicle_count,
        "config": config,
        "baseline": baseline["result"].to_dict(), "baseline_details": baseline["details"],
        "baseline_inference": baseline["inference"],
        "optimized": verified.to_dict(), "optimized_details": opt_details,
        "delay_reduction_pct": (
            -pct_change(
                baseline["result"].average_delay_s,
                verified.average_delay_s,
            )
            if baseline["result"].average_delay_s > 0
            else None
        ),
        "alternatives": alternatives, "trace": found.search_trace,
        "evaluations": found.evaluations, "iterations": found.iterations,
        "stop_reason": found.stop_reason, "data_source": "LIVE SUMO RUN (dashboard)",
        "folder": folder.relative_to(ROOT).as_posix(),
    }


# ----------------------------------------------------------------------------
# SUMO GUI replay
# ----------------------------------------------------------------------------
def replay_config(run: dict, which: str, alt_id: str | None = None) -> Path:
    """Return a .sumocfg for 'baseline', 'optimized' or a chosen alternative."""
    from simulation import stadium_sim as sim
    scenario = run["scenario"]
    if which == "baseline":
        allocation = run["baseline"]["allocation_counts"]
        name = "baseline"
    else:
        allocation = find_alternative(run, alt_id)["simulation"]["allocation_counts"] if alt_id \
            else run["optimized"]["allocation_counts"]
        name = alt_id or "optimized"
    folder = LIVE_DIR / "replays" / f"{run['key'].replace(':', '_')}_{name}"
    folder.mkdir(parents=True, exist_ok=True)
    route_file = sim.write_route_file(run["config"], allocation, run["seed"], folder / "plan.rou.xml")
    return sim.write_sumocfg(folder / "plan.sumocfg", route_file, seed=run["seed"], gui=True)


def gui_command(cfg: Path) -> str:
    try:
        shown = cfg.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = str(cfg)
    return f"sumo-gui -c {shown}"


def launch_gui(cfg: Path) -> tuple[bool, str]:
    exe = shutil.which("sumo-gui")
    if not exe:
        return False, "sumo-gui was not found on PATH. Copy the command and run it from the project folder."
    subprocess.Popen([exe, "-c", str(cfg)], cwd=str(ROOT))
    return True, "SUMO GUI started on this computer (it opens on the machine running Streamlit)."


# ----------------------------------------------------------------------------
# Exports
# ----------------------------------------------------------------------------
def export_selected_plan(run: dict, alt_id: str) -> dict:
    alt = find_alternative(run, alt_id)
    sim = alt["simulation"]
    return {
        "scenario": run["scenario"], "seed": run["seed"], "network_version": run["network_version"],
        "data_source": run["label"], "vehicle_count": run["vehicle_count"],
        "selected_alternative_id": alt_id,
        "algorithm_recommended_id": next(a["alternative_id"] for a in run["alternatives"] if a["is_recommended"]),
        "selected_is_algorithm_recommendation": alt["is_recommended"],
        "allocation_counts": sim["allocation_counts"],
        "metrics": {k: sim[k] for k, *_ in METRICS},
        "knowledge_decision": alt["inference"]["decision"],
        "fired_rule_ids": alt["inference"]["fired_rule_ids"],
        "explanation_summary": alt["explanation"].get("summary"),
        "warnings": list(sim["warnings"]) + list(alt["inference"]["warnings"])
                    + list(alt["explanation"].get("warnings", [])),
        "capacity_issues": capacity_issues(run["config"], sim["allocation_counts"]),
        "note": "Modeled results (limited search budget); not a global optimum or a real-world safety guarantee. "
                "The traffic manager makes the final decision.",
    }


def export_comparison(run: dict) -> dict:
    return {
        "scenario": run["scenario"], "seed": run["seed"], "network_version": run["network_version"],
        "data_source": run["label"], "baseline": run["baseline"], "optimized": run["optimized"],
        "delay_change_pct": pct_change(run["baseline"]["average_delay_s"], run["optimized"]["average_delay_s"]),
        "clearance_change_s": run["optimized"]["clearance_time_s"] - run["baseline"]["clearance_time_s"],
        "baseline_decision": run["baseline_inference"]["decision"],
        "evaluations": run["evaluations"], "stop_reason": run["stop_reason"],
    }


def export_excel(run, alt_id):
    from io import BytesIO
    plan = export_selected_plan(run, alt_id)
    risk = risk_for(run, find_alternative(run, alt_id))
    summary = [{"Metric": label, "Baseline": run["baseline"][key], "Optimized": run["optimized"][key]} for key, label, *_ in METRICS]
    metadata = {"scenario": run["scenario"], "vehicles": run["vehicle_count"], "vehicle_speed_kmh": run["config"].vehicle_speed_kmh, "seed": run["seed"], "source": run["label"], "selected_plan": alt_id}
    def flatten(d):
        return {k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in d.items()}
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame([metadata]).to_excel(writer, sheet_name="Summary", index=False)
        pd.DataFrame(summary).to_excel(writer, sheet_name="Summary", index=False, startrow=3)
        alternatives_table(run).to_excel(writer, sheet_name="Alternatives", index=False)
        pd.DataFrame([flatten(plan)]).to_excel(writer, sheet_name="Selected Plan", index=False)
        pd.DataFrame([flatten(c) for c in risk.get("cases", [])] or [flatten(risk)]).to_excel(writer, sheet_name="Risk Analysis", index=False)
    return output.getvalue()
