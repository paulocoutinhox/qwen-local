import hashlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import cli, downloader, model_store, process_state
from app.runtime import server_command
from app.settings import Settings


class PortabilityTests(unittest.TestCase):
    def test_small_model_settings_and_native_command(self):
        with patch.dict(os.environ, {"MODEL": "small", "GPU_LAYERS": "0", "PROFILE": "performance"}, clear=True):
            settings = Settings.from_environment()

        self.assertEqual(settings.quant, "Q4_K_M")
        self.assertEqual(settings.alias, "qwen-coder")
        self.assertFalse(settings.mtp)
        self.assertEqual(settings.kv_type, "f16")
        command = server_command(settings, Path("model.gguf"))
        self.assertEqual(command[command.index("-ngl") + 1], "0")
        self.assertEqual(command[command.index("--alias") + 1], "qwen-coder")
        self.assertNotIn("--lazy-mode", command)
        self.assertNotIn("draft-mtp", command)

    def test_small_manifest_uses_official_single_file(self):
        settings = Settings(model="small", quant="Q4_K_M")
        names = model_store.shard_names(settings)
        self.assertEqual(names, ["qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"])
        data = b"GGUFsmall"
        sha = hashlib.sha256(data).hexdigest()
        response = {"sha": "a" * 40, "siblings": [{"rfilename": names[0], "size": len(data), "lfs": {"sha256": sha}}]}
        with patch.object(downloader.urllib.request, "urlopen", return_value=io.BytesIO(json.dumps(response).encode())) as fetch:
            manifest = downloader.fetch_manifest(settings)

        self.assertEqual(manifest["repo"], model_store.SMALL_REPO)
        self.assertEqual(manifest["files"][names[0]]["sha256"], sha)
        self.assertIn(model_store.SMALL_REPO, fetch.call_args.args[0])
        self.assertEqual(model_store.remote_name(settings, names[0]), names[0])

    def test_smoke_uses_small_model_without_mutating_environment(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(cli, "runtime_check"), patch.object(cli, "download") as download, patch.object(cli, "project_lock"), patch.object(cli, "demo") as demo:

            def check_environment(settings):
                self.assertEqual(dict(os.environ), {})
                self.assertEqual(settings.model, "small")

            download.side_effect = check_environment
            self.assertEqual(cli.main(["smoke", "--gpu-layers", "0"]), 0)
            self.assertNotIn("MODEL", os.environ)
            self.assertNotIn("QUANT", os.environ)
            self.assertNotIn("PROFILE", os.environ)

        settings = download.call_args.args[0]
        self.assertEqual((settings.model, settings.profile, settings.gpu_layers), ("small", "eco", 0))
        self.assertEqual(demo.call_args.args[0], settings)

    def test_smoke_rejects_empty_prompt_before_downloading(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(cli, "runtime_check") as check, patch.object(cli, "download") as download:
            self.assertEqual(cli.main(["smoke", "--prompt", ""]), 1)
            check.assert_not_called()
            download.assert_not_called()

    def test_windows_identity_and_shutdown_check(self):
        with patch.object(process_state.sys, "platform", "win32"), patch.object(process_state, "windows_process", return_value="123456 1048576"):
            self.assertEqual(process_state.process_identity(123), "windows:123456")

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "server.json"
            path.touch()
            state = {"pid": 123, "identity": "windows:123456"}
            with patch.object(process_state.sys, "platform", "win32"), patch.object(process_state, "STATE", path), patch.object(process_state, "process_identity", side_effect=["windows:123456", None, None]), patch.object(process_state, "windows_process") as process:
                process_state.terminate(state)

            process.assert_called_once_with(123, "windows:123456")
            self.assertFalse(path.exists())
