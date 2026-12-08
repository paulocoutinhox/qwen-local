import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from app import cli, process_state, server
from app.json_store import write_json
from app.project_lock import project_lock
from app.settings import Settings


class ServerTests(unittest.TestCase):
    def test_demo_stops_on_failure(self):
        with patch.object(server, "start", return_value={"pid": 123}), patch.object(cli, "run_client", side_effect=RuntimeError("failed")), patch.object(server, "stop") as stop:
            with self.assertRaisesRegex(RuntimeError, "failed"):
                cli.demo(Settings(), "test", None)

            stop.assert_called_once_with({"pid": 123})

    def test_demo_preserves_existing_server(self):
        with patch.object(server, "start", return_value=None), patch.object(cli, "run_client"), patch.object(server, "stop") as stop:
            cli.demo(Settings(), "test", None)
            stop.assert_not_called()

    def test_restart_preserves_server_when_model_is_missing(self):
        state = {"port": 8080}
        with patch.object(server, "owned_state", return_value=state), patch.object(server, "runtime_check"), patch.object(server, "model_files", side_effect=FileNotFoundError("model missing")), patch.object(server, "stop") as stop, patch.object(server, "start") as start:
            with self.assertRaisesRegex(FileNotFoundError, "model missing"):
                server.restart(Settings())

            stop.assert_not_called()
            start.assert_not_called()

    def test_restart_preserves_server_when_target_port_is_busy(self):
        with patch.object(server, "owned_state", return_value={"port": 8080}), patch.object(server, "port_free", return_value=False), patch.object(server, "stop") as stop:
            with self.assertRaisesRegex(RuntimeError, "Port already in use"):
                server.restart(Settings(port=9090))

            stop.assert_not_called()

    def test_restart_validates_and_replaces_owned_server(self):
        state = {"port": 8080}
        settings = Settings()
        manager = Mock()
        with patch.object(server, "owned_state", return_value=state), patch.object(server, "runtime_check", manager.runtime_check), patch.object(server, "model_files", manager.model_files), patch.object(server, "stop", manager.stop), patch.object(server, "start", manager.start):
            server.restart(settings)

        self.assertEqual([call[0] for call in manager.mock_calls], ["runtime_check", "model_files", "stop", "start"])
        manager.stop.assert_called_once_with(state)
        manager.start.assert_called_once_with(settings)

    def test_reject_unowned_server(self):
        with patch.object(server, "owned_state", return_value=None), patch.object(server, "healthy", return_value=True), patch.object(server, "require_normal_pressure"):
            with self.assertRaisesRegex(RuntimeError, "Matching project server"):
                server.require_ready(Settings())

    def test_reject_port_conflict(self):
        with patch.object(server, "owned_state", return_value=None), patch.object(server, "port_free", return_value=False), patch.object(server, "Popen") as spawn:
            with self.assertRaisesRegex(RuntimeError, "Port already in use"):
                server.start(Settings())

            spawn.assert_not_called()

    def test_stale_pid_is_not_terminated(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "server.json"
            state = {"pid": 123, "identity": "old process", "config": {}, "port": 8080}
            write_json(path, state)
            with patch.object(process_state, "STATE", path), patch.object(process_state, "process_identity", return_value="new process"), patch.object(process_state.os, "kill") as kill:
                self.assertIsNone(process_state.owned_state())
                kill.assert_not_called()
                self.assertFalse(path.exists())

    def test_start_failure_reaps_child(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            child = Mock(pid=123)
            child.poll.return_value = None
            replacements = {
                "STATE": path / "server.json",
                "LOG": path / "server.log",
                "owned_state": Mock(return_value=None),
                "port_free": Mock(return_value=True),
                "model_files": Mock(return_value=[path / "model.gguf"]),
                "runtime_check": Mock(),
                "require_normal_pressure": Mock(),
                "process_identity": Mock(return_value=None),
            }
            with patch.multiple(server, **replacements), patch.object(server, "Popen", return_value=child):
                with self.assertRaisesRegex(RuntimeError, "Server exited"):
                    server.start(Settings())

            child.terminate.assert_called_once()
            child.wait.assert_called_once_with(timeout=15)
            self.assertFalse((path / "server.json").exists())

    def test_start_rejects_identity_change_during_readiness(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            child = Mock(pid=123)
            child.poll.return_value = None
            replacements = {
                "STATE": path / "server.json",
                "LOG": path / "server.log",
                "owned_state": Mock(return_value=None),
                "port_free": Mock(return_value=True),
                "model_files": Mock(return_value=[path / "model.gguf"]),
                "runtime_check": Mock(),
                "require_normal_pressure": Mock(),
                "process_identity": Mock(side_effect=["first", "changed"]),
                "healthy": Mock(return_value=True),
                "launch_guard": Mock(),
            }
            with patch.multiple(server, **replacements), patch.object(server, "Popen", return_value=child):
                with self.assertRaisesRegex(RuntimeError, "Server identity changed during startup"):
                    server.start(Settings())

            child.terminate.assert_called_once()
            child.wait.assert_called_once_with(timeout=15)
            self.assertFalse((path / "server.json").exists())

    def test_mismatched_settings_are_rejected(self):
        state = {"config": Settings(context=4096).server_settings(), "port": 8080}
        with patch.object(server, "owned_state", return_value=state):
            with self.assertRaisesRegex(RuntimeError, "different settings"):
                server.start(Settings())

    def test_demo_does_not_load_model_for_invalid_prompt(self):
        with patch.object(server, "start") as start, self.assertRaisesRegex(ValueError, "Prompt cannot be empty"):
            cli.demo(Settings(), "  ", None)

        start.assert_not_called()

    def test_lock_reports_contention_and_releases(self):
        with tempfile.TemporaryDirectory() as temporary, patch("app.project_lock.RUNTIME", Path(temporary)):
            with project_lock("server"):
                with self.assertRaisesRegex(RuntimeError, "Another server operation"):
                    with project_lock("server"):
                        self.fail("Concurrent operation acquired the lock")

            with project_lock("server"):
                self.assertTrue((Path(temporary) / "server.lock").exists())

    def test_real_child_lifecycle(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)
            settings = Settings(port=port)
            tests = Path(__file__).resolve().parent
            script = "import sys; from http.server import HTTPServer; sys.path.insert(0, sys.argv[1]); from fake_inference_handler import FakeInferenceHandler; HTTPServer(('127.0.0.1', int(sys.argv[2])), FakeInferenceHandler).serve_forever()"
            command = [sys.executable, "-c", script, str(tests), str(port)]
            replacements = {"STATE": path / "server.json", "LOG": path / "server.log", "model_files": Mock(return_value=[path / "model.gguf"]), "runtime_check": Mock(), "require_normal_pressure": Mock(), "launch_guard": Mock(), "server_command": Mock(return_value=command)}
            children = []
            spawn = subprocess.Popen

            def capture_child(*args, **kwargs):
                child = spawn(*args, **kwargs)
                children.append(child)
                return child

            with patch.multiple(server, **replacements), patch.object(process_state, "STATE", path / "server.json"), patch.object(server, "Popen", side_effect=capture_child):
                try:
                    state = server.start(settings)
                    self.assertIsNotNone(state)
                    self.assertEqual(process_state.process_identity(state["pid"]), state["identity"])
                    self.assertIsNone(server.start(settings))
                    server.require_ready(settings)
                    server.stop(state)
                    self.assertFalse((path / "server.json").exists())
                    self.assertIsNone(process_state.owned_state())
                finally:
                    for child in children:
                        if child.poll() is None:
                            child.kill()

                        child.wait(timeout=5)
