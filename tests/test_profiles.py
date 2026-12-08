import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qwen_local import profiles
from qwen_local.json_store import write_json
from qwen_local.runtime import server_command
from qwen_local.settings import Settings


class ProfileTests(unittest.TestCase):
    def test_profiles_generate_distinct_native_parameters(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = [Settings.from_environment(name) for name in profiles.PROFILE_NAMES]

        self.assertEqual([item.context for item in settings], [4096, 8192, 8192, 16384])
        self.assertEqual([item.margin for item in settings], [6144, 4096, 3072, 2048])
        for item in settings:
            command = server_command(item, Path("/tmp/model.gguf"))
            self.assertEqual(command[command.index("-b") + 1], str(item.batch))
            self.assertEqual(command[command.index("-t") + 1], "-1" if item.threads == "auto" else str(item.threads))
            self.assertEqual(command[command.index("--cache-type-k") + 1], "q8_0")
            self.assertEqual("draft-mtp" in command, item.mtp)
            self.assertNotIn("--mlock", command)

    def test_overrides(self):
        with patch.dict(os.environ, {"PROFILE": "performance", "THREADS": "6", "BATCH": "256", "MICROBATCH": "128", "MTP": "false", "KV_TYPE": "f16"}, clear=True):
            settings = Settings.from_environment()

        self.assertEqual((settings.threads, settings.batch, settings.microbatch, settings.mtp, settings.kv_type), (6, 256, 128, False, "f16"))

    def test_invalid_profiles_and_overrides(self):
        for environment in ({"PROFILE": "missing"}, {"MICROBATCH": "2048"}, {"FIT_MARGIN": "0"}, {"MTP": "maybe"}, {"KV_TYPE": "invalid"}, {"PROFILE": "auto", "THREADS": "8"}):
            with self.subTest(environment=environment), patch.dict(os.environ, environment, clear=True), self.assertRaises(ValueError):
                Settings.from_environment()

    def test_auto_requires_report(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(profiles, "OPTIMIZATION_FILE", Path(temporary) / "report.json"):
            with self.assertRaisesRegex(RuntimeError, "make optimize"):
                profiles.optimized_profile("UD-IQ3_XXS")

    def test_auto_rejects_stale_report(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(profiles, "OPTIMIZATION_FILE", Path(temporary) / "report.json"), patch.object(profiles, "fingerprint", return_value={"runtime": "new"}):
            write_json(profiles.OPTIMIZATION_FILE, {"schema": 1, "quant": "UD-IQ3_XXS", "fingerprint": {"runtime": "old"}, "selected": "eco"})
            with self.assertRaisesRegex(RuntimeError, "outdated"):
                profiles.optimized_profile("UD-IQ3_XXS")

    def test_auto_resolves_selected_profile(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(profiles, "OPTIMIZATION_FILE", Path(temporary) / "report.json"), patch.object(profiles, "fingerprint", return_value={"runtime": "same"}), patch.dict(os.environ, {"PROFILE": "auto"}, clear=True):
            write_json(profiles.OPTIMIZATION_FILE, {"schema": 1, "quant": "UD-IQ3_XXS", "fingerprint": {"runtime": "same"}, "selected": "performance"})
            settings = Settings.from_environment()
            self.assertEqual(settings.profile, "performance")
            self.assertTrue(settings.mtp)
