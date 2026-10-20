"""Manual host-only checks of result comparability, using synthetic numbers."""

import copy
import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "ai_experiment", Path(__file__).resolve().parents[1] / "tools/ai_experiment.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ResultChecks(unittest.TestCase):
    def setUp(self):
        self.experiment = {"id": "example", "kind": "planned_experiment", "allowed_condition_differences": []}
        conditions = dict(hardware_profile="synthetic", firmware="synthetic", workload="synthetic-only",
                          model_sha256="1" * 64, input_sha256="2" * 64, cache_state="same-stratum",
                          precision="F32", memory_budget_bytes=1024, settings={"seed": 1})
        self.record = dict(schema=1, experiment_id="example", base_commit="a" * 40, status="measured",
                           control=dict(artifact_sha256="3" * 64, conditions=conditions, seconds=[10] * 5),
                           candidate=dict(artifact_sha256="4" * 64, conditions=copy.deepcopy(conditions), seconds=[9] * 5),
                           checks={k: True for k in MODULE.CHECKS}, evidence_sha256=["5" * 64])

    def check(self):
        return MODULE.check_record(self.record, self.experiment)

    def test_synthetic_comparison_never_auto_adopts(self):
        result = self.check()
        self.assertAlmostEqual(result["reduction_percent"], 10)
        self.assertEqual(result["adoption"], "manual_review_required")

    def test_condition_mismatches_are_rejected(self):
        for key, value in [("input_sha256", "6" * 64), ("cache_state", "different"),
                           ("precision", "F16"), ("settings", {"seed": 2})]:
            with self.subTest(key=key):
                changed = copy.deepcopy(self.record)
                changed["candidate"]["conditions"][key] = value
                with self.assertRaises(ValueError):
                    MODULE.check_record(changed, self.experiment)

    def test_nonfinite_nonpositive_boolean_or_short_samples_rejected(self):
        for samples in ([1] * 4, [float("nan")] * 5, [float("inf")] * 5,
                        [0] * 5, [-1] * 5, [True] * 5):
            with self.subTest(samples=str(samples)):
                self.record["candidate"]["seconds"] = samples
                with self.assertRaises(ValueError):
                    self.check()

    def test_unconfirmed_and_failed_checks_are_distinct(self):
        self.record["checks"]["quality"] = None
        with self.assertRaises(ValueError):
            self.check()
        self.record["checks"]["quality"] = False
        self.assertFalse(self.check()["declared_checks_pass"])

    def test_precision_difference_only_on_declared_branch(self):
        self.record["candidate"]["conditions"]["precision"] = "F16-input-F32-acc"
        with self.assertRaises(ValueError):
            self.check()
        self.experiment["allowed_condition_differences"] = ["precision"]
        result = self.check()
        self.assertEqual(result["conditions_allowed_to_change"], ["precision"])
        self.assertEqual(result["adoption"], "manual_review_required")

    def test_pending_record_is_never_performance_evidence(self):
        self.record["status"] = "not_run"
        self.record["checks"] = {k: None for k in MODULE.CHECKS}
        with self.assertRaises(ValueError):
            self.check()
        for arm in ("control", "candidate"):
            self.record[arm]["seconds"] = []
        self.assertFalse(self.check()["performance_verified"])

    def test_research_branch_cannot_claim_measured_protocol(self):
        self.experiment["kind"] = "research_only"
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_intervention_condition_rejected(self):
        self.experiment["allowed_condition_differences"] = ["pipeline_cache_policy"]
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
