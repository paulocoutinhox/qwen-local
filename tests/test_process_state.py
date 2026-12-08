import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from qwen_local import process_state
from qwen_local.json_store import write_json


class ProcessStateTests(unittest.TestCase):
    def test_identity_ignores_mutable_status_and_command(self):
        results = [subprocess.CompletedProcess([], 0, "R Mon Dec  7 08:30:00 2026\n", ""), subprocess.CompletedProcess([], 0, "Ss Mon Dec  7 08:30:00 2026\n", "")]
        with patch.object(process_state.sys, "platform", "linux"), patch.object(process_state.subprocess, "run", side_effect=results) as run:
            self.assertEqual(process_state.process_identity(123), process_state.process_identity(123))

        for call in run.call_args_list:
            self.assertNotIn("command=", call.args[0])
            self.assertEqual(call.kwargs["env"]["LC_ALL"], "C")
            self.assertEqual(call.kwargs["env"]["TZ"], "UTC0")

    def test_dead_and_zombie_processes_are_absent(self):
        results = [subprocess.CompletedProcess([], 1, "", ""), subprocess.CompletedProcess([], 0, "Z Mon Dec  7 08:30:00 2026\n", "")]
        with patch.object(process_state.sys, "platform", "linux"), patch.object(process_state.subprocess, "run", side_effect=results):
            self.assertIsNone(process_state.process_identity(123))
            self.assertIsNone(process_state.process_identity(123))

    def test_inspection_failure_preserves_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "server.json"
            state = {"pid": 123, "identity": "Mon Dec 7 08:30:00 2026", "config": {}, "port": 8080}
            write_json(path, state)
            result = subprocess.CompletedProcess([], 1, "", "permission denied")
            with patch.object(process_state.sys, "platform", "linux"), patch.object(process_state, "STATE", path), patch.object(process_state.subprocess, "run", return_value=result), patch.object(process_state.os, "kill") as kill:
                with self.assertRaisesRegex(RuntimeError, "Unable to read process identity"):
                    process_state.owned_state()

                kill.assert_not_called()
                self.assertTrue(path.exists())
