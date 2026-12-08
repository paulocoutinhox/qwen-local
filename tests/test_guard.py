import signal
import unittest
from unittest.mock import patch

from qwen_local import guard, hardware


class GuardTests(unittest.TestCase):
    def test_pressure_mapping(self):
        with patch.object(hardware.sys, "platform", "darwin"), patch.object(hardware, "sysctl", side_effect=["1", "2", "4", "99", OSError("unavailable")]):
            self.assertEqual([hardware.memory_pressure() for _ in range(5)], ["normal", "warning", "critical", "unknown", "unknown"])

    def test_swap_units(self):
        with patch.object(hardware.sys, "platform", "darwin"), patch.object(hardware, "sysctl", return_value="total = 2.00G used = 1.25G free = 0.75G"):
            self.assertEqual(hardware.swap_used_mib(), 1280.0)

    def test_warning_and_unknown_block_new_work(self):
        for pressure in ("warning", "critical", "unknown"):
            with patch.object(hardware, "memory_pressure", return_value=pressure), self.assertRaises(RuntimeError):
                hardware.require_normal_pressure()

    def test_pressure_error_reports_swap(self):
        with patch.object(hardware, "memory_pressure", return_value="warning"), patch.object(hardware, "swap_used_mib", return_value=24576):
            with self.assertRaisesRegex(RuntimeError, "Swap used: 24.0 GiB"):
                hardware.require_normal_pressure()

    def test_sustained_critical_terminates_matching_pid(self):
        with patch.object(guard, "process_identity", return_value="owned"), patch.object(guard, "memory_pressure", side_effect=["critical", "normal", "critical", "critical", "critical"]), patch.object(guard.time, "sleep"), patch.object(guard.os, "kill") as kill:
            guard.watch(123, "owned")
            kill.assert_called_once_with(123, signal.SIGTERM)

    def test_guard_never_signals_reused_pid(self):
        with patch.object(guard, "process_identity", side_effect=["owned", "owned", "owned", "different"]), patch.object(guard, "memory_pressure", return_value="critical"), patch.object(guard.time, "sleep"), patch.object(guard.os, "kill") as kill:
            guard.watch(123, "owned")
            kill.assert_not_called()

    def test_guard_retries_inspection_failure_without_signaling(self):
        with patch.object(guard, "process_identity", side_effect=[RuntimeError("unavailable"), "owned", "owned", "owned", RuntimeError("unavailable"), "different"]), patch.object(guard, "memory_pressure", return_value="critical"), patch.object(guard.time, "sleep"), patch.object(guard.os, "kill") as kill:
            guard.watch(123, "owned")
            kill.assert_not_called()
