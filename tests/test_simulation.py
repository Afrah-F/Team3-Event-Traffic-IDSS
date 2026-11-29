"""Tests for Student 1's stadium network, demand generation and SUMO integration.

Run from the repository root:
    python -m unittest tests.test_simulation -v

SUMO-backed tests are skipped automatically when SUMO is not installed.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "simulation"))

import stadium_sim as sim  # noqa: E402
from shared.schema import ROUTE_IDS  # noqa: E402

HAS_SUMO = shutil.which("sumo") is not None or bool(os.environ.get("SUMO_HOME"))


class SharedAssumptionsTest(unittest.TestCase):
    """The simulation must keep the team-agreed scenario values."""

    def setUp(self):
        self.shared = sim.load_scenarios()

    def test_agreed_values_preserved(self):
        self.assertEqual(self.shared["seed"], 42)
        self.assertEqual(self.shared["departure_window_s"], 1800)
        self.assertEqual({k: v["vehicle_count"] for k, v in self.shared["scenarios"].items()},
                         {"low": 400, "medium": 800, "high": 1200})

    def test_baseline_allocation_matches_weights(self):
        expected = {
            "low": {"R1": 120, "R2": 60, "R3": 48, "R4": 44, "R5": 40, "R6": 36, "R7": 28, "R8": 24},
            "medium": {"R1": 240, "R2": 120, "R3": 96, "R4": 88, "R5": 80, "R6": 72, "R7": 56,
                       "R8": 48},
            "high": {"R1": 360, "R2": 180, "R3": 144, "R4": 132, "R5": 120, "R6": 108, "R7": 84,
                     "R8": 72},
        }
        for scenario, counts in expected.items():
            total = self.shared["scenarios"][scenario]["vehicle_count"]
            allocation = sim.baseline_allocation(total, self.shared["baseline_route_weights"])
            self.assertEqual(allocation, counts, scenario)
            self.assertEqual(sum(allocation.values()), total)

    def test_high_baseline_exceeds_r1_capacity_is_reported(self):
        config = sim.scenario_config("high", self.shared)
        allocation = sim.baseline_allocation(1200, self.shared["baseline_route_weights"])
        warnings = sim.capacity_warnings(config, allocation)
        self.assertEqual(len(warnings), 1)
        self.assertIn("R1", warnings[0])


class NetworkAssetsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sumolib
        cls.mapping = sim.load_mapping()
        cls.net = sumolib.net.readNet(str(sim.NETWORK_FILE), withPrograms=True)

    def test_four_parking_lots_and_eight_gates(self):
        self.assertEqual(set(self.mapping["origins"]), set(sim.LOTS))
        self.assertEqual(set(self.mapping["gates"]), set(ROUTE_IDS))
        for lot in sim.LOTS:
            self.assertTrue(self.net.hasEdge(f"{lot}_aisle"))
        for route in ROUTE_IDS:
            self.assertTrue(self.net.hasEdge(f"{route}_approach"))
            self.assertTrue(self.net.hasEdge(f"{route}_exit"))

    def test_every_lot_reaches_every_gate_with_connected_edges(self):
        for route in ROUTE_IDS:
            for lot in sim.LOTS:
                edges = self.mapping["routes"][route][lot].split()
                self.assertEqual(edges[0], f"{lot}_aisle")
                self.assertEqual(edges[-2:], [f"{route}_approach", f"{route}_exit"])
                for a, b in zip(edges, edges[1:]):
                    successors = {e.getID() for e in self.net.getEdge(a).getOutgoing()}
                    self.assertIn(b, successors, f"{lot}->{route}: {a} not connected to {b}")

    def test_parking_lots_connect_to_ring_road(self):
        for lot in sim.LOTS:
            successors = {e.getID() for e in self.net.getEdge(f"{lot}_exit").getOutgoing()}
            self.assertEqual(len(successors), 2, lot)  # both ring directions
            self.assertTrue(all(s.startswith("ring_") for s in successors))

    def test_gate_signals_match_calibration(self):
        calibration = json.loads((sim.BASE / "gate_calibration.json").read_text())["gates"]
        for route in ROUTE_IDS:
            tls = self.net.getTLS(f"gate_{route}")
            program = list(tls.getPrograms().values())[0]
            phases = program.getPhases()
            self.assertEqual(phases[0].state, "G")
            self.assertAlmostEqual(phases[0].duration, calibration[route]["green_s"])
            self.assertAlmostEqual(sum(p.duration for p in phases), calibration[route]["cycle_s"])

    def test_calibrated_capacity_close_to_config(self):
        calibration = json.loads((sim.BASE / "gate_calibration.json").read_text())["gates"]
        capacity = sim.load_scenarios()["route_capacity"]
        for route in ROUTE_IDS:
            self.assertEqual(calibration[route]["target_vehicles_per_window"], capacity[route])
            self.assertLess(abs(calibration[route]["relative_error"]), 0.06, route)


class DemandGenerationTest(unittest.TestCase):
    def setUp(self):
        self.shared = sim.load_scenarios()
        self.config = sim.scenario_config("medium", self.shared)
        self.allocation = sim.baseline_allocation(800, self.shared["baseline_route_weights"])

    def test_counts_window_and_lot_balance(self):
        assignments = sim.vehicle_assignments(self.config, self.allocation, 42)
        self.assertEqual(len(assignments), 800)
        for route in ROUTE_IDS:
            self.assertEqual(sum(1 for g, _, _ in assignments if g == route),
                             self.allocation[route])
        departs = [d for _, _, d in assignments]
        self.assertEqual(departs[0], 0.0)
        self.assertLess(max(departs), self.config.departure_window_s)
        for lot in sim.LOTS:
            self.assertEqual(sum(1 for _, l, _ in assignments if l == lot), 200)

    def test_deterministic_for_same_seed(self):
        a = sim.vehicle_assignments(self.config, self.allocation, 42)
        b = sim.vehicle_assignments(self.config, self.allocation, 42)
        c = sim.vehicle_assignments(self.config, self.allocation, 7)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_same_vehicle_order_as_student2_generator(self):
        """Baseline and optimised runs share the gate sequence and departure times."""
        try:
            from optimization.traci_runner import generate_route_file
        except ImportError as error:  # traci missing
            self.skipTest(str(error))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "s2.rou.xml"
            generate_route_file(self.config, self.allocation, {r: "x" for r in ROUTE_IDS},
                                out, 42)
            theirs = [(v.get("route"), float(v.get("depart")))
                      for v in ET.parse(out).getroot().iter("vehicle")]
        ours = [(g, round(d, 3)) for g, _, d in
                sim.vehicle_assignments(self.config, self.allocation, 42)]
        self.assertEqual(ours, theirs)

    def test_route_file_is_valid_xml_with_all_vehicles(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = sim.write_route_file(self.config, self.allocation, 42, Path(tmp) / "m.rou.xml")
            root = ET.parse(path).getroot()
        self.assertEqual(len(root.findall("route")), 32)
        self.assertEqual(len(root.findall("vehicle")), 800)

    def test_invalid_allocation_rejected(self):
        bad = dict(self.allocation, R1=self.allocation["R1"] + 1)
        with self.assertRaises(ValueError):
            sim.vehicle_assignments(self.config, bad, 42)


@unittest.skipUnless(HAS_SUMO, "SUMO not installed")
class SumoIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = sim.load_scenarios()
        cls.config = sim.scenario_config("low", cls.shared)
        cls.allocation = sim.baseline_allocation(400, cls.shared["baseline_route_weights"])

    def test_low_baseline_completes_and_is_reproducible(self):
        first, details = sim.run_simulation(self.config, self.allocation, 42)
        second, _ = sim.run_simulation(self.config, self.allocation, 42)
        self.assertEqual(first.status, "success", first.warnings)
        self.assertEqual(first.completed_vehicles, 400)
        self.assertEqual(first.departed_vehicles, 400)
        self.assertEqual(details["teleports"], 0)
        self.assertEqual(details["collisions"], 0)
        for metric in ("average_delay_s", "average_travel_time_s", "clearance_time_s",
                       "mean_queue_vehicles"):
            self.assertEqual(getattr(first, metric), getattr(second, metric), metric)
        self.assertGreaterEqual(first.clearance_time_s, max(
            d for _, _, d in sim.vehicle_assignments(self.config, self.allocation, 42)))

    def test_evaluator_rejects_over_capacity_without_simulating(self):
        config = sim.scenario_config("high", self.shared)
        allocation = sim.baseline_allocation(1200, self.shared["baseline_route_weights"])
        result = sim.create_stadium_evaluator()(config, allocation, 42)
        self.assertEqual(result.status, "infeasible")

    def test_hill_climbing_runs_with_stadium_evaluator(self):
        from optimization.hill_climbing import hill_climbing
        result = hill_climbing(self.config, sim.create_stadium_evaluator(),
                               initial_allocation=self.allocation, step_size=20,
                               max_iterations=1, max_evaluations=3)
        self.assertEqual(result.best_result.status, "success")
        self.assertLessEqual(result.evaluations, 3)
        self.assertEqual(sum(result.best_allocation.values()), 400)

    def test_hill_climbing_high_starts_from_feasible_allocation(self):
        """High baseline is infeasible (R1 360 > 300); the default start must be feasible."""
        from optimization.constraints import create_initial_allocation, is_feasible
        from optimization.hill_climbing import hill_climbing
        config = sim.scenario_config("high", self.shared)
        baseline = sim.baseline_allocation(1200, self.shared["baseline_route_weights"])
        self.assertFalse(is_feasible(config, baseline))
        start = create_initial_allocation(config)
        self.assertTrue(is_feasible(config, start))
        result = hill_climbing(config, sim.create_stadium_evaluator(), step_size=20,
                               max_iterations=1, max_evaluations=2)
        self.assertEqual(result.search_trace[0]["allocation"], start)
        self.assertTrue(result.search_trace[0]["valid"])
        self.assertEqual(result.best_result.status, "success")
        self.assertEqual(result.best_result.completed_vehicles, 1200)
        self.assertTrue(is_feasible(config, result.best_allocation))


if __name__ == "__main__":
    unittest.main()
