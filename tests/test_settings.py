import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app import cli
from app.runtime import runtime_environment, server_command
from app.settings import Settings


class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings.from_environment()

        self.assertEqual(settings.context, 8192)
        self.assertEqual(settings.quant, "UD-IQ3_XXS")
        command = server_command(settings, Path("/tmp/model.gguf"))
        for flag in ("--lazy-mode", "--load-mode", "--cache-ram", "--fit-target"):
            self.assertIn(flag, command)

        self.assertIn("127.0.0.1", command)
        self.assertNotIn("--mlock", command)

    def test_explicit_environment_does_not_mutate_process_environment(self):
        with patch.dict(os.environ, {"MODEL": "qwen4", "PORT": "8080"}, clear=True):
            settings = Settings.from_environment(environment={"MODEL": "small", "PROFILE": "eco", "PORT": "9090"})
            self.assertEqual(dict(os.environ), {"MODEL": "qwen4", "PORT": "8080"})

        self.assertEqual((settings.model, settings.profile, settings.port), ("small", "eco", 9090))

    def test_cli_passes_options_without_mutating_environment(self):
        with patch.dict(os.environ, {"MODEL": "qwen4", "PORT": "8080"}, clear=True), patch.object(cli, "project_lock"), patch.object(cli.server, "start") as start:

            def check_environment(settings):
                self.assertEqual(dict(os.environ), {"MODEL": "qwen4", "PORT": "8080"})
                self.assertEqual((settings.model, settings.profile, settings.port), ("small", "eco", 9090))

            start.side_effect = check_environment
            self.assertEqual(cli.main(["start", "--model", "small", "--profile", "eco", "--port", "9090"]), 0)
            start.assert_called_once()

    def test_invalid_settings(self):
        for environment in ({"CONTEXT": "1024"}, {"QUANT": "../escape"}, {"PORT": "0"}, {"TEMPERATURE": "nan"}, {"THREADS": "0"}):
            with self.subTest(environment=environment), patch.dict(os.environ, environment, clear=True), self.assertRaises(ValueError):
                Settings.from_environment()

    def test_client_settings_do_not_require_restart(self):
        self.assertEqual(Settings(max_tokens=512, temperature=0.5).server_settings(), Settings().server_settings())

    def test_command_prints_without_starting(self):
        output = io.StringIO()
        with patch.dict(os.environ, {}, clear=True), patch.object(cli, "project_lock"), patch.object(cli, "model_files", return_value=[Path("/tmp/model with spaces.gguf")]), patch.object(cli.server, "start") as start, redirect_stdout(output):
            self.assertEqual(cli.main(["command"]), 0)

        self.assertIn("'/tmp/model with spaces.gguf'" if sys.platform != "win32" else "model with spaces.gguf", output.getvalue())
        start.assert_not_called()

    def test_native_environment_cannot_override_project_flags(self):
        with patch.dict(os.environ, {"LLAMA_ARG_HOST": "0.0.0.0", "LLAMA_ARG_MLOCK": "1", "PATH": "/usr/bin"}, clear=True):
            self.assertEqual(runtime_environment(), {"PATH": "/usr/bin"})
