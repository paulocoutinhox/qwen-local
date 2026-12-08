import argparse
import json
import os
import shlex
import signal
import subprocess
import sys
import time
from dataclasses import asdict
from pathlib import Path
from types import FrameType

from qwen_local import benchmark, server
from qwen_local.downloader import download
from qwen_local.hardware import hardware_info, memory_pressure, swap_used_mib
from qwen_local.inference import generate, validate_request
from qwen_local.model_store import model_files
from qwen_local.process_state import server_rss_mib
from qwen_local.profiles import OPTIMIZATION_FILE, PROFILE_NAMES
from qwen_local.project_lock import project_lock
from qwen_local.runtime import doctor, server_command
from qwen_local.settings import PERFORMANCE_OVERRIDES, Settings


def run_client(settings: Settings, prompt: str | None, output: str | None) -> None:
    prompt = prompt if prompt is not None else input("Prompt: ")
    server.require_ready(settings)
    generate(settings, prompt, Path(output).expanduser() if output else None)


def demo(settings: Settings, prompt: str | None, output: str | None) -> None:
    prompt = prompt if prompt is not None else input("Prompt: ")
    validate_request(prompt, Path(output).expanduser() if output else None)
    started = server.start(settings)
    try:
        run_client(settings, prompt, output)
    finally:
        if started is not None:
            server.stop(started)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download, serve and test Qwen locally.")
    parser.add_argument("task", choices=("download", "verify", "start", "stop", "restart", "status", "run", "demo", "doctor", "profiles", "hardware", "monitor", "benchmark", "benchmark-all", "optimize", "performance", "command"))
    parser.add_argument("--prompt", default=os.getenv("PROMPT") or None)
    parser.add_argument("--output", default=os.getenv("OUTPUT") or None)
    args = parser.parse_args(argv)
    try:
        if args.task == "profiles":
            for name in PROFILE_NAMES:
                print(json.dumps(asdict(Settings.from_environment(name, overrides=False))))

            print("auto: run make optimize to select a measured profile.")
            return 0

        if args.task == "hardware":
            print(json.dumps(hardware_info(), indent=2))
            return 0

        if args.task == "monitor":
            while True:
                print(f"Memory pressure: {memory_pressure()} | Swap used MiB: {swap_used_mib()} | Server RSS MiB: {server_rss_mib()}", flush=True)
                time.sleep(3)

        if args.task == "performance":
            if not OPTIMIZATION_FILE.exists():
                raise RuntimeError("No optimization report. Run make optimize.")

            print(OPTIMIZATION_FILE.read_text(encoding="utf-8"))
            return 0

        if args.task == "doctor":
            doctor()
            return 0

        if args.task in ("download", "verify"):
            settings = Settings.from_environment("balanced", overrides=False)
            if args.task == "download":
                download(settings)
            else:
                with project_lock("download"):
                    model_files(settings, deep=True)
                    print("All model checksums match.")

            return 0

        if args.task == "command":
            settings = Settings.from_environment()
            with project_lock("download"):
                print(shlex.join(server_command(settings, model_files(settings)[0])))

            return 0

        with project_lock("server"):
            if args.task == "optimize":
                benchmark.optimize()
            elif args.task == "benchmark-all":
                if any(key in os.environ for key in PERFORMANCE_OVERRIDES):
                    raise ValueError("Remove performance overrides before comparing profiles.")

                results = benchmark.compare([Settings.from_environment(name, overrides=False) for name in PROFILE_NAMES])
                return 0 if len(results) == len(PROFILE_NAMES) and all("error" not in result for result in results) else 1
            elif args.task == "benchmark":
                result = benchmark.benchmark_profile(Settings.from_environment())
                print(json.dumps(result, indent=2))
                return 0
            elif args.task == "stop":
                server.stop()
            elif args.task == "status":
                server.status()
            else:
                settings = Settings.from_environment()
                if args.task == "restart":
                    server.stop()
                    server.start(settings)
                elif args.task == "start":
                    server.start(settings)
                elif args.task == "run":
                    run_client(settings, args.prompt, args.output)
                elif args.task == "demo":
                    demo(settings, args.prompt, args.output)

    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0


def interrupt(signum: int, frame: FrameType | None) -> None:
    raise KeyboardInterrupt


def entrypoint() -> None:
    signal.signal(signal.SIGTERM, interrupt)
    sys.exit(main())
