import os
import signal
import subprocess
import sys
import time

from qwen_local.hardware import memory_pressure
from qwen_local.process_state import process_identity

SAMPLE_SECONDS = 3
CRITICAL_SAMPLES = 3


def watch(pid: int, identity: str) -> None:
    critical_count = 0
    previous = None
    while True:
        try:
            if process_identity(pid) != identity:
                return

            pressure = memory_pressure()
            if pressure != previous:
                print(f"Memory guard: {pressure}", flush=True)
                previous = pressure

            critical_count = critical_count + 1 if pressure == "critical" else 0
            if critical_count >= CRITICAL_SAMPLES:
                if process_identity(pid) != identity:
                    return

                print("Memory guard: sustained critical pressure; stopping llama-server.", flush=True)
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass

                return
        except (OSError, RuntimeError, subprocess.SubprocessError) as error:
            print(f"Memory guard: process inspection or shutdown failed: {error}", flush=True)
            critical_count = 0

        time.sleep(SAMPLE_SECONDS)


if __name__ == "__main__":
    watch(int(sys.argv[1]), sys.argv[2])
