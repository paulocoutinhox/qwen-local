import json
import subprocess
import sys
import time
from subprocess import Popen

from qwen_local.hardware import require_normal_pressure
from qwen_local.json_store import write_json
from qwen_local.local_http import base_url, healthy, port_free
from qwen_local.model_store import model_files
from qwen_local.paths import LOG, ROOT, STATE
from qwen_local.process_state import detached_options, owned_state, process_identity, terminate
from qwen_local.runtime import runtime_check, runtime_environment, server_command
from qwen_local.settings import Settings


def launch_guard(pid: int, identity: str) -> None:
    if sys.platform != "darwin":
        return

    with LOG.open("a", encoding="utf-8") as log:
        Popen([sys.executable, "-m", "qwen_local.guard", str(pid), identity], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)


def start(settings: Settings) -> dict | None:
    state = owned_state()
    if state:
        if state["config"] != settings.server_settings():
            raise RuntimeError("Server uses different settings. Run make restart.")

        if not healthy(state["port"]):
            raise RuntimeError("Existing server is not ready. Check make logs or restart.")

        print("Server already running.")
        return None

    if not port_free(settings.port):
        raise RuntimeError("Port already in use by another process. Choose another PORT.")

    require_normal_pressure()
    runtime_check(settings)
    paths = model_files(settings)
    command = server_command(settings, paths[0])
    process = None
    ready = False
    try:
        LOG.write_text("", encoding="utf-8")
        with LOG.open("a", encoding="utf-8") as log:
            process = Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, **detached_options(), env=runtime_environment())

        identity = process_identity(process.pid)
        if not identity or process.poll() is not None:
            raise RuntimeError(f"Server exited. See {LOG}")

        state = {"pid": process.pid, "identity": identity, "port": settings.port, "config": settings.server_settings()}
        write_json(STATE, state)
        launch_guard(process.pid, identity)

        print(f"Loading model. Logs: {LOG}", flush=True)
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Server exited with code {process.returncode}. See {LOG}")

            if healthy(settings.port):
                require_normal_pressure()
                if process.poll() is not None or process_identity(process.pid) != identity:
                    raise RuntimeError(f"Server identity changed during startup. See {LOG}")

                ready = True
                print(f"Server ready: {base_url(settings.port)}/v1")
                return state

            time.sleep(1)

        raise RuntimeError(f"Server readiness timeout. See {LOG}")
    finally:
        if not ready:
            if process is not None and process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)

            STATE.unlink(missing_ok=True)


def stop(expected: dict | None = None) -> None:
    state = owned_state()
    if state and (expected is None or state == expected):
        terminate(state)
        print("Server stopped.")
        return

    print("No matching project server running.")


def status() -> None:
    state = owned_state()
    if not state:
        print("Server stopped.")
        return

    readiness = "ready" if healthy(state["port"]) else "not ready"
    print(f"PID {state['pid']}: {readiness}; {base_url(state['port'])}/v1")
    print(json.dumps(state["config"], indent=2))


def require_ready(settings: Settings) -> None:
    require_normal_pressure()
    state = owned_state()
    if not state or state["config"] != settings.server_settings() or not healthy(settings.port):
        raise RuntimeError("Matching project server is not ready. Run make start or make restart.")
