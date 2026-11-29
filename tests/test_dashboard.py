"""Dashboard tests: loader, scenario consistency, selection, error handling."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))

import services as svc  # noqa: E402
from services import DashboardDataError  # noqa: E402

EXPECTED = {"low": 400, "medium": 800, "high": 1200}


class SavedLoaderTests(unittest.TestCase):
    def test_each_scenario_loads_with_correct_demand(self):
        for scenario, demand in EXPECTED.items():
            run = svc.load_saved_run(scenario)
            self.assertEqual(run["vehicle_count"], demand)
            self.assertEqual(run["baseline"]["scenario_id"], scenario)
            self.assertEqual(sum(run["optimized"]["allocation_counts"].values()), demand)
            self.assertEqual(len(run["alternatives"]), 25)

    def test_exactly_one_recommended(self):
        for scenario in EXPECTED:
            run = svc.load_saved_run(scenario)
            self.assertEqual(sum(a["is_recommended"] for a in run["alternatives"]), 1)

    def test_unknown_scenario_is_rejected(self):
        with self.assertRaises(DashboardDataError):
            svc.load_saved_run("nonexistent")

    def test_missing_folder_has_no_silent_fallback(self):
        original = svc.saved_folder
        try:
            svc.saved_folder = lambda s: ROOT / "results" / "does_not_exist"
            with self.assertRaises(DashboardDataError):
                svc.load_saved_run("low")
        finally:
            svc.saved_folder = original


class SelectionTests(unittest.TestCase):
    def test_high_baseline_rejected_and_recommended_accepted(self):
        run = svc.load_saved_run("high")
        self.assertEqual(run["baseline_inference"]["decision"], "reject")
        rec = next(a for a in run["alternatives"] if a["is_recommended"])
        self.assertTrue(svc.is_selectable(rec))

    def test_rejected_candidate_cannot_be_selected(self):
        alt = {"inference": {"decision": "reject"}, "simulation": {"status": "success"}}
        self.assertFalse(svc.is_selectable(alt))
        alt = {"inference": {"decision": "accept"}, "simulation": {"status": "infeasible"}}
        self.assertFalse(svc.is_selectable(alt))

    def test_unknown_alternative_raises(self):
        with self.assertRaises(DashboardDataError):
            svc.find_alternative(svc.load_saved_run("low"), "Option_999")


class RiskAndExportTests(unittest.TestCase):
    def test_high_recommended_shorter_window_flags_r2(self):
        run = svc.load_saved_run("high")
        rec = next(a for a in run["alternatives"] if a["is_recommended"])
        risk = svc.risk_for(run, rec)
        self.assertEqual(len(risk["cases"]), 5)
        flagged = [c for c in risk["cases"] if not c["capacity_feasible"]]
        self.assertTrue(any("R2" in c["exceeded_routes"] for c in flagged))

    def test_export_contains_run_identity(self):
        run = svc.load_saved_run("medium")
        plan = svc.export_selected_plan(run, "Option_1")
        for key in ("scenario", "seed", "network_version", "selected_alternative_id", "warnings"):
            self.assertIn(key, plan)
        self.assertEqual(sum(plan["allocation_counts"].values()), 800)

    def test_pct_change(self):
        self.assertAlmostEqual(svc.pct_change(100, 80), -20.0)
        self.assertIsNone(svc.pct_change(0, 5))


class ConfigTests(unittest.TestCase):
    def test_custom_demand_over_capacity_rejected(self):
        with self.assertRaises(DashboardDataError):
            svc.build_config("medium", 42, 999999)

    def test_bad_seed_rejected(self):
        with self.assertRaises(DashboardDataError):
            svc.build_config("medium", -1, None)

    def test_custom_demand_uses_custom_scenario(self):
        cfg = svc.build_config("medium", 42, 100)
        self.assertEqual((cfg.scenario_id, cfg.vehicle_count), ("custom", 100))


if __name__ == "__main__":
    unittest.main()