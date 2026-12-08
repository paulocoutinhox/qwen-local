import os
import subprocess
import tempfile
import threading
import unittest
from http.server import HTTPServer
from pathlib import Path
from unittest.mock import patch

from app import benchmark
from app.json_store import read_json
from app.settings import Settings
from fake_inference_handler import FakeInferenceHandler


class BenchmarkTests(unittest.TestCase):
    def test_native_completion_metrics(self):
        with HTTPServer(("127.0.0.1", 0), FakeInferenceHandler) as server, patch.object(benchmark, "require_normal_pressure"), patch.object(benchmark, "memory_pressure", return_value="normal"), patch.object(benchmark, "swap_used_mib", side_effect=[10.0, 12.0]):
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                sample = benchmark.measure(Settings(port=server.server_port), "int main()")
                self.assertEqual(sample["tokens"], 128)
                self.assertEqual(sample["decode_tps"], 50.0)
                self.assertEqual(sample["prefill_tps"], 300.0)
                self.assertEqual(sample["pressure"], ["normal"])
                self.assertEqual(sample["swap_delta_mib"], 2.0)
                self.assertGreater(sample["end_to_end_tps"], 0)
                self.assertGreaterEqual(sample["first_token_s"], 0)
                self.assertLessEqual(sample["first_token_s"], sample["elapsed_s"])
            finally:
                server.shutdown()
                thread.join()

    def test_eligibility_requires_telemetry(self):
        sample = {"pressure": ["normal"], "swap_delta_mib": 1.0}
        self.assertTrue(benchmark.eligible([sample, sample]))
        for invalid in ({"pressure": ["warning"], "swap_delta_mib": 1.0}, {"pressure": ["normal"], "swap_delta_mib": None}, {"pressure": ["normal"], "swap_delta_mib": 129.0}):
            self.assertFalse(benchmark.eligible([sample, invalid]))

    def test_select_profile_prefers_lower_resource_near_tie(self):
        results = [{"profile": "balanced", "eligible": True, "score": 49.0}, {"profile": "performance", "eligible": True, "score": 50.0}, {"profile": "maximum", "eligible": False, "score": 90.0}]
        self.assertEqual(benchmark.select_profile(results), "balanced")
        with self.assertRaisesRegex(RuntimeError, "No profile passed"):
            benchmark.select_profile([results[-1]])

    def test_benchmark_stops_owned_server_on_error(self):
        state = {"pid": 123}
        with patch.object(benchmark, "owned_state", return_value=None), patch.object(benchmark.server, "start", return_value=state), patch.object(benchmark.server, "stop") as stop, patch.object(benchmark, "measure", side_effect=RuntimeError("failed")):
            with self.assertRaisesRegex(RuntimeError, "failed"):
                benchmark.benchmark_profile(Settings())

            stop.assert_called_once_with(state)

    def test_compare_continues_after_runtime_command_failure(self):
        settings = Settings()
        success = {"profile": settings.profile, "eligible": True, "score": 10}
        failure = subprocess.CalledProcessError(1, ["llama-server", "--help"])
        with patch.object(benchmark, "owned_state", return_value=None), patch.object(benchmark, "memory_pressure", return_value="normal"), patch.object(benchmark, "benchmark_profile", side_effect=[failure, success]):
            results = benchmark.compare([settings, settings])

        self.assertFalse(results[0]["eligible"])
        self.assertIn("error", results[0])
        self.assertEqual(results[1], success)

    def test_optimize_persists_measured_selection(self):
        results = [{"profile": name, "eligible": True, "score": score} for name, score in zip(benchmark.PROFILE_NAMES, [20, 40, 50, 48])]
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {}, clear=True), patch.object(benchmark.sys, "platform", "darwin"), patch.object(benchmark, "fingerprint", return_value={"runtime": "test"}), patch.object(benchmark, "compare", return_value=results):
            path = Path(temporary) / "optimization.json"
            with patch.object(benchmark, "OPTIMIZATION_FILE", path):
                benchmark.optimize()
                report = read_json(path)

        self.assertEqual(report["selected"], "performance")
        self.assertEqual(report["results"], results)

    def test_incomplete_comparison_does_not_replace_report(self):
        with tempfile.TemporaryDirectory() as temporary, patch.dict(os.environ, {}, clear=True), patch.object(benchmark.sys, "platform", "darwin"), patch.object(benchmark, "fingerprint", return_value={"runtime": "test"}), patch.object(benchmark, "compare", return_value=[]):
            path = Path(temporary) / "optimization.json"
            path.write_text("previous", encoding="utf-8")
            with patch.object(benchmark, "OPTIMIZATION_FILE", path), self.assertRaisesRegex(RuntimeError, "before all profiles"):
                benchmark.optimize()

            self.assertEqual(path.read_text(encoding="utf-8"), "previous")
