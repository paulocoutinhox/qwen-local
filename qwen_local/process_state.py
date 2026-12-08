import contextlib
import os
import signal
import subprocess
import time

from qwen_local.json_store import read_json
from qwen_local.paths import STATE


def process_identity(pid: int) -> str | None:
    environment = {**os.environ, "LC_ALL": "C", "TZ": "UTC0"}
    result = subprocess.run(["ps", "-p", str(pid), "-o", "stat=", "-o", "lstart="], capture_output=True, text=True, timeout=5, env=environment)
    fields = result.stdout.split()
    if result.returncode == 1 and not fields and not result.stderr.strip():
        return None

    if result.returncode or len(fields) != 6:
        raise RuntimeError(f"Unable to read process identity for PID {pid}: {result.stderr.strip() or 'unexpected ps output'}")

    if fields[0].startswith("Z"):
        return None

    return " ".join(fields[1:])


def owned_state() -> dict | None:
    if not STATE.exists():
        return None

    state = read_json(STATE)
    if type(state.get("pid")) is not int or state["pid"] <= 1 or not isinstance(state.get("identity"), str) or not state["identity"] or not isinstance(state.get("config"), dict) or type(state.get("port")) is not int:
        raise ValueError("Invalid server state. Inspect the runtime directory before proceeding.")

    if process_identity(state["pid"]) != state["identity"]:
        STATE.unlink(missing_ok=True)
        return None

    return state


def terminate(state: dict) -> None:
    pid = state["pid"]
    if process_identity(pid) == state["identity"]:
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGTERM)

        deadline = time.monotonic() + 15
        while process_identity(pid) == state["identity"] and time.monotonic() < deadline:
            time.sleep(0.2)

        if process_identity(pid) == state["identity"]:
            raise RuntimeError(f"Server PID {pid} did not stop. Inspect it before retrying.")

    STATE.unlink(missing_ok=True)


def server_rss_mib() -> float | None:
    try:
        state = read_json(STATE)
        pid = state["pid"]
        if type(pid) is not int or pid <= 1 or process_identity(pid) != state["identity"]:
            return None

        result = subprocess.run(["ps", "-p", str(pid), "-o", "rss="], capture_output=True, text=True, check=True, timeout=5)
        return int(result.stdout.strip()) / 1024
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError):
        return None
