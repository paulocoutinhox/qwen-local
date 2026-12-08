import http.client
import json
import math
import os
import statistics
import subprocess
import sys
import threading
import time
from collections.abc import Mapping
from datetime import datetime, timezone

from app import server
from app.hardware import memory_pressure, require_normal_pressure, swap_used_mib
from app.inference import stream_events
from app.json_store import write_json
from app.local_http import connection
from app.process_state import owned_state
from app.profiles import OPTIMIZATION_FILE, PROFILE_NAMES, fingerprint
from app.settings import PERFORMANCE_OVERRIDES, Settings

LONG_CONTEXT = "\n".join(f"def transform_{index}(value: int) -> int: return value + {index}" for index in range(90))
PROMPTS = ("// C++23: implement a bounded thread-safe queue with condition variables.\n#include <mutex>\n", LONG_CONTEXT + "\n# Implement a registry of these transforms with validation and type hints.\n")
TOKEN_COUNT = 128


def measure(settings: Settings, prompt: str) -> dict:
    require_normal_pressure()
    observed = set()
    done = threading.Event()

    def sample_pressure() -> None:
        while not done.is_set():
            observed.add(memory_pressure())
            done.wait(1)

    client = connection(settings.port, timeout=180)
    sampler = threading.Thread(target=sample_pressure)
    swap_before = swap_used_mib()
    sampler.start()
    started = time.perf_counter()
    first_token = None
    result = None
    try:
        payload = {"prompt": prompt, "n_predict": TOKEN_COUNT, "temperature": 0, "seed": 42, "ignore_eos": True, "cache_prompt": False, "stream": True}
        client.request("POST", "/completion", body=json.dumps(payload), headers={"Content-Type": "application/json"})
        with client.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(f"Benchmark HTTP {response.status}: {response.read(2048).decode(errors='replace')}")

            for event in stream_events(response, native=True):
                if event.get("error"):
                    raise RuntimeError(str(event["error"]))

                if first_token is None and (event.get("tokens") or event.get("content")):
                    first_token = time.perf_counter() - started

                if event.get("stop") is True:
                    result = event

    except http.client.HTTPException as error:
        raise RuntimeError(f"Benchmark HTTP transport failed: {error}") from error
    finally:
        elapsed = time.perf_counter() - started
        client.close()
        done.set()
        sampler.join()

    observed.add(memory_pressure())
    swap_after = swap_used_mib()
    if result is None or first_token is None:
        raise RuntimeError("Benchmark stream did not complete.")

    timings = result["timings"]
    if timings["predicted_n"] != TOKEN_COUNT or result.get("truncated") or elapsed <= 0:
        raise RuntimeError("Incomplete benchmark sample.")

    decode = float(timings["predicted_per_second"])
    prefill = float(timings["prompt_per_second"])
    if not all(math.isfinite(value) and value > 0 for value in (decode, prefill)):
        raise ValueError("Invalid benchmark timings.")

    return {"tokens": TOKEN_COUNT, "elapsed_s": elapsed, "first_token_s": first_token, "end_to_end_tps": TOKEN_COUNT / elapsed, "decode_tps": decode, "prefill_tps": prefill, "pressure": sorted(observed), "swap_delta_mib": swap_after - swap_before if swap_after is not None and swap_before is not None else None}


def eligible(samples: list[dict]) -> bool:
    return len(samples) == len(PROMPTS) and all(sample["pressure"] == ["normal"] and sample["swap_delta_mib"] is not None and sample["swap_delta_mib"] <= 128 for sample in samples)


def benchmark_profile(settings: Settings) -> dict:
    if owned_state():
        raise RuntimeError("Stop the project server before benchmarking.")

    swap_before = swap_used_mib()
    started = server.start(settings)
    try:
        samples = [measure(settings, prompt) for prompt in PROMPTS]
        swap_after = swap_used_mib()
        swap_delta = swap_after - swap_before if swap_after is not None and swap_before is not None else None
        accepted = eligible(samples) and swap_delta is not None and swap_delta <= 128
        return {"profile": settings.profile, "settings": settings.server_settings(), "samples": samples, "swap_delta_mib": swap_delta, "eligible": accepted, "score": statistics.median(sample["end_to_end_tps"] for sample in samples)}
    finally:
        if started is not None:
            server.stop(started)


def compare(settings_list: list[Settings]) -> list[dict]:
    if owned_state():
        raise RuntimeError("Stop the project server before benchmarking.")

    results = []
    for settings in settings_list:
        if memory_pressure() not in ("normal", "unsupported"):
            print("Benchmark stopped because of memory pressure.", file=sys.stderr)
            break
        print(f"Benchmark: {settings.profile}", flush=True)
        try:
            result = benchmark_profile(settings)
        except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
            result = {"profile": settings.profile, "eligible": False, "error": str(error)}

        results.append(result)
        print(json.dumps(result, indent=2), flush=True)
        if owned_state():
            raise RuntimeError("Benchmark server did not stop. Inspect it before continuing.")

    return results


def select_profile(results: list[dict]) -> str:
    candidates = [result for result in results if result.get("eligible")]
    if not candidates:
        raise RuntimeError("No profile passed the memory and benchmark criteria.")

    # Prefer a lower resource profile when throughput is within 3% of the best.
    best = max(result["score"] for result in candidates)
    return next(name for name in PROFILE_NAMES if any(result["profile"] == name and result["score"] >= best * 0.97 for result in candidates))


def optimize(environment: Mapping[str, str] | None = None) -> None:
    environment = os.environ if environment is None else environment
    if sys.platform != "darwin":
        raise RuntimeError("Automatic optimization requires macOS memory telemetry.")

    if any(key in environment for key in PERFORMANCE_OVERRIDES):
        raise ValueError("Remove performance overrides before optimization.")

    settings_list = [Settings.from_environment(name, overrides=False, environment=environment) for name in PROFILE_NAMES]
    quant = settings_list[0].quant
    before = fingerprint(quant)
    results = compare(settings_list)
    if fingerprint(quant) != before:
        raise RuntimeError("Model, runtime or profiles changed during optimization. Retry.")

    if len(results) != len(PROFILE_NAMES):
        raise RuntimeError("Optimization stopped before all profiles were evaluated. Free memory and retry.")

    selected = select_profile(results)
    report = {"schema": 1, "quant": quant, "fingerprint": before, "selected": selected, "results": results, "created_at": datetime.now(timezone.utc).isoformat()}
    write_json(OPTIMIZATION_FILE, report)
    print(f"Selected profile: {selected}. Report: {OPTIMIZATION_FILE}")
    print("Use uv run main.py start --profile auto with the same model and quantization.")
