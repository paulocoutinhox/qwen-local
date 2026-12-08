import contextlib
import os
import signal
import subprocess
import sys
import time

from qwen_local.json_store import read_json
from qwen_local.paths import STATE


def windows_process(pid: int, identity: str | None = None) -> str:
    if type(pid) is not int or pid <= 1:
        raise ValueError("Invalid process PID.")

    script = f"$ErrorActionPreference = 'Stop'; try {{ $p = Get-Process -Id {pid} -ErrorAction Stop }} catch {{ if ($_.FullyQualifiedErrorId -like 'NoProcessFoundForGivenId*') {{ exit 0 }}; throw }}; $ticks = $p.StartTime.ToUniversalTime().Ticks;"
    if identity is None:
        script += " Write-Output ('{0} {1}' -f $ticks, $p.WorkingSet64)"
    else:
        prefix, separator, ticks = identity.partition(":")
        if prefix != "windows" or not separator or not ticks.isascii() or not ticks.isdecimal():
            raise ValueError("Invalid Windows process identity.")

        script += f" if ($ticks -eq {ticks}) {{ $p.Kill(); $p.WaitForExit(15000) | Out-Null }}"

    result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True, text=True, check=True, timeout=25)
    return result.stdout.strip()


def process_identity(pid: int) -> str | None:
    if sys.platform == "win32":
        fields = windows_process(pid).split()
        if not fields:
            return None

        if len(fields) != 2 or not all(field.isascii() and field.isdecimal() for field in fields):
            raise RuntimeError(f"Invalid process inspection result for PID {pid}.")

        return f"windows:{fields[0]}"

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


def detached_options() -> dict:
    if sys.platform == "win32":
        return {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}

    return {"start_new_session": True}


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
        if sys.platform == "win32":
            windows_process(pid, state["identity"])
        else:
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
        if type(pid) is not int or pid <= 1:
            return None

        if sys.platform == "win32":
            fields = windows_process(pid).split()
            if len(fields) != 2 or f"windows:{fields[0]}" != state["identity"]:
                return None

            return int(fields[1]) / 1048576

        if process_identity(pid) != state["identity"]:
            return None

        result = subprocess.run(["ps", "-p", str(pid), "-o", "rss="], capture_output=True, text=True, check=True, timeout=5)
        return int(result.stdout.strip()) / 1024
    except OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError:
        return None
