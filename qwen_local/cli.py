import argparse
import json
import os
import shlex
import shutil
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
from qwen_local.paths import LOG, ROOT
from qwen_local.process_state import server_rss_mib
from qwen_local.profiles import OPTIMIZATION_FILE, PROFILE_NAMES
from qwen_local.project_lock import project_lock
from qwen_local.runtime import doctor, runtime_check, server_command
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


def development_task(task: str) -> int:
    ruff = ["uvx", "ruff@0.17.0"]
    if task == "format":
        subprocess.run([*ruff, "check", "--select", "I", "--fix", "."], check=True)
        subprocess.run([*ruff, "format", "."], check=True)
    if task in ("lint", "check"):
        subprocess.run([*ruff, "check", "."], check=True)
        subprocess.run([*ruff, "format", "--check", "--diff", "."], check=True)
    if task in ("test", "check"):
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], check=True)

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download, serve and test Qwen locally.")
    parser.add_argument("task", nargs="?", choices=("download", "verify", "start", "stop", "restart", "status", "run", "demo", "doctor", "profiles", "hardware", "monitor", "benchmark", "benchmark-all", "optimize", "performance", "command", "smoke", "test", "lint", "format", "check", "logs", "clean"))
    parser.add_argument("--model", choices=("qwen4", "small"))
    parser.add_argument("--profile", choices=(*PROFILE_NAMES, "auto"))
    parser.add_argument("--gpu-layers", type=int)
    parser.add_argument("--quant")
    parser.add_argument("--port", type=int)
    parser.add_argument("--prompt", default=os.getenv("PROMPT") or None)
    parser.add_argument("--output", default=os.getenv("OUTPUT") or None)
    args = parser.parse_args(argv)
    if args.task is None:
        parser.print_help()
        return 0

    options = {"MODEL": args.model, "PROFILE": args.profile, "GPU_LAYERS": args.gpu_layers, "QUANT": args.quant, "PORT": args.port}
    previous = {key: os.environ.get(key) for key in options}
    try:
        for key, value in options.items():
            if value is not None:
                os.environ[key] = str(value)

        if args.task in ("test", "lint", "format", "check"):
            return development_task(args.task)

        if args.task == "clean":
            directories = [ROOT / ".ruff_cache", ROOT / "__pycache__"]
            for directory in (ROOT / "qwen_local", ROOT / "tests"):
                directories.extend(directory.rglob("__pycache__"))

            for directory in directories:
                if directory.is_dir() and not directory.is_symlink():
                    shutil.rmtree(directory)

            print("Project caches removed. Models, runtime state and outputs preserved.")
            return 0

        if args.task == "logs":
            print(LOG.read_text(encoding="utf-8", errors="replace"), end="")
            return 0

        if args.task == "smoke":
            if args.model == "qwen4" or args.quant not in (None, "Q4_K_M"):
                raise ValueError("Smoke requires the small model with Q4_K_M.")

            os.environ.update(MODEL="small", QUANT="Q4_K_M", PROFILE=args.profile or "eco")
            settings = Settings.from_environment()
            runtime_check(settings)
            download(settings)
            with project_lock("server"):
                demo(settings, args.prompt or "Write a C function that adds two integers.", args.output)

            return 0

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
            doctor(Settings.from_environment())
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
                command = server_command(settings, model_files(settings)[0])
                print("& " + " ".join("'" + arg.replace("'", "''") + "'" for arg in command) if sys.platform == "win32" else shlex.join(command))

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

    except KeyboardInterrupt, EOFError:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    return 0


def interrupt(signum: int, frame: FrameType | None) -> None:
    raise KeyboardInterrupt


def entrypoint() -> None:
    signal.signal(signal.SIGTERM, interrupt)
    sys.exit(main())
