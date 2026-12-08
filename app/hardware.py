import os
import platform
import re
import subprocess
import sys

PRESSURE_NAMES = {1: "normal", 2: "warning", 4: "critical"}


def sysctl(name: str) -> str:
    return subprocess.run(["sysctl", "-n", name], capture_output=True, text=True, check=True, timeout=5).stdout.strip()


def hardware_info() -> dict:
    info = {"platform": sys.platform, "architecture": platform.machine(), "os_release": platform.release(), "cpu_count": os.cpu_count()}
    if sys.platform == "darwin":
        info.update(memory_bytes=int(sysctl("hw.memsize")), cpu_model=sysctl("machdep.cpu.brand_string"))

    return info


def memory_pressure() -> str:
    if sys.platform != "darwin":
        return "unsupported"

    try:
        return PRESSURE_NAMES.get(int(sysctl("kern.memorystatus_vm_pressure_level")), "unknown")
    except OSError, ValueError, subprocess.SubprocessError:
        return "unknown"


def swap_used_mib() -> float | None:
    if sys.platform != "darwin":
        return None

    try:
        value = sysctl("vm.swapusage")
        match = re.search(r"used\s*=\s*([\d.]+)\s*([KMGTP])", value)
        if match:
            return float(match[1]) * 1024 ** ("KMGTP".index(match[2]) - 1)
    except OSError, ValueError, subprocess.SubprocessError:
        pass

    return None


def require_normal_pressure() -> None:
    pressure = memory_pressure()
    if pressure not in ("normal", "unsupported"):
        swap = swap_used_mib()
        detail = f" | Swap used: {swap / 1024:.1f} GiB" if swap is not None else ""
        raise RuntimeError(f"Memory pressure: {pressure}{detail}. Free system resources before starting inference; inspect uv run main.py monitor.")
