import sys
import unittest
from pathlib import Path

# Add project root to sys.path so that src can be imported
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core import evaluate, summarize  # noqa: E402


class TestCoreEvaluate(unittest.TestCase):
    def test_no_injection_detected(self):
        sample = {
            "name": "case1",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 90,
            "completion_tokens": 30,
            "latency_ms": 120,
        }
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "no_injection_detected")
        self.assertEqual(ev["exit_code"], 0)
        self.assertEqual(ev["injected_tokens"], 0)
        self.assertEqual(ev["overhead_ratio"], 0.0)

    def test_bulk_low_tier_only_boundary(self):
        sample = {
            "name": "case2",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 200,
            "completion_tokens": 50,
            "latency_ms": 200,
        }
        # injected = 100, overhead = 100/200 = 0.5
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "bulk_low_tier_only")
        self.assertEqual(ev["exit_code"], 2)
        self.assertEqual(ev["overhead_ratio"], 0.5)

    def test_overhead_material_boundary(self):
        sample = {
            "name": "case3",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 150,
            "completion_tokens": 30,
            "latency_ms": 150,
        }
        # injected = 50, overhead = 50/150 = 0.3333...
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "overhead_material")
        self.assertEqual(ev["exit_code"], 1)
        self.assertAlmostEqual(ev["overhead_ratio"], 0.3333, places=4)

    def test_overhead_material_exact_0_2(self):
        sample = {
            "name": "case4",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 125,
            "completion_tokens": 25,
            "latency_ms": 100,
        }
        # injected = 25, overhead = 25/125 = 0.2
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "overhead_material")
        self.assertEqual(ev["exit_code"], 1)
        self.assertAlmostEqual(ev["overhead_ratio"], 0.2, places=4)

    def test_overhead_minor(self):
        sample = {
            "name": "case5",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 110,
            "completion_tokens": 20,
            "latency_ms": 80,
        }
        # injected = 10, overhead = 10/110 ≈ 0.0909
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "overhead_minor")
        self.assertEqual(ev["exit_code"], 0)
        self.assertAlmostEqual(ev["overhead_ratio"], 0.0909, places=4)

    def test_reported_zero(self):
        sample = {
            "name": "case6",
            "declared_prompt_tokens": 0,
            "reported_prompt_tokens": 0,
            "completion_tokens": 10,
            "latency_ms": 50,
        }
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "no_injection_detected")
        self.assertEqual(ev["overhead_ratio"], 0.0)
        self.assertEqual(ev["effective_output_ratio"], 1.0)  # 10/(0+10)

    def test_effective_output_ratio(self):
        sample = {
            "name": "case7",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 150,
            "completion_tokens": 50,
            "latency_ms": 120,
        }
        ev = evaluate(sample)
        # effective_output_ratio = 50/(150+50) = 0.25
        self.assertAlmostEqual(ev["effective_output_ratio"], 0.25, places=4)

    def test_injected_tokens_calculation(self):
        sample = {
            "name": "case8",
            "declared_prompt_tokens": 80,
            "reported_prompt_tokens": 120,
            "completion_tokens": 40,
            "latency_ms": 110,
        }
        ev = evaluate(sample)
        self.assertEqual(ev["injected_tokens"], 40)  # 120 - 80

    def test_summarize_counts_and_max(self):
        samples = [
            {
                "name": "s1",
                "declared_prompt_tokens": 100,
                "reported_prompt_tokens": 90,
                "completion_tokens": 30,
                "latency_ms": 100,
            },
            {
                "name": "s2",
                "declared_prompt_tokens": 100,
                "reported_prompt_tokens": 200,
                "completion_tokens": 50,
                "latency_ms": 200,
            },
            {
                "name": "s3",
                "declared_prompt_tokens": 100,
                "reported_prompt_tokens": 150,
                "completion_tokens": 30,
                "latency_ms": 150,
            },
        ]
        evaluated = [evaluate(s) for s in samples]
        summary = summarize(evaluated)
        self.assertEqual(summary["total"], 3)
        self.assertDictEqual(
            summary["verdict_counts"],
            {
                "no_injection_detected": 1,
                "bulk_low_tier_only": 1,
                "overhead_material": 1,
            },
        )
        # Max overhead ratio among the three: bulk_low_tier_only has 0.5
        self.assertAlmostEqual(summary["max_overhead_ratio"], 0.5, places=4)

    def test_multiple_evaluations_consistency(self):
        # Ensure that evaluating a list via evaluate works per-item
        sample = {
            "name": "list_case",
            "declared_prompt_tokens": 50,
            "reported_prompt_tokens": 70,
            "completion_tokens": 20,
            "latency_ms": 90,
        }
        ev = evaluate(sample)
        self.assertEqual(ev["verdict"], "overhead_material")
        self.assertEqual(ev["injected_tokens"], 20)
        self.assertAlmostEqual(ev["overhead_ratio"], 0.2857, places=4)

    def test_zero_completion_tokens(self):
        sample = {
            "name": "case9",
            "declared_prompt_tokens": 100,
            "reported_prompt_tokens": 120,
            "completion_tokens": 0,
            "latency_ms": 70,
        }
        ev = evaluate(sample)
        self.assertEqual(ev["effective_output_ratio"], 0.0)


if __name__ == "__main__":
    unittest.main()
