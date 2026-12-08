import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

from qwen_local.local_http import HOST
from qwen_local.paths import GIB, ROOT
from qwen_local.settings import Settings


def server_command(settings: Settings, model_path: Path) -> list[str]:
    command = ["llama-server", "-m", str(model_path), "--alias", settings.alias, "--host", HOST, "--port", str(settings.port)]
    threads = "-1" if settings.threads == "auto" else str(settings.threads)
    command += ["-c", str(settings.context), "-np", "1", "-t", threads, "-tb", threads, "-b", str(settings.batch), "-ub", str(settings.microbatch)]
    command += ["--jinja", "--cache-type-k", settings.kv_type, "--cache-type-v", settings.kv_type]
    if settings.model == "qwen4":
        command += ["--load-mode", "mmap", "--lazy-mode", "on", "-fa", "on", "--fit", "on", "--fit-target", str(settings.margin), "--cache-ram", "0", "--reasoning", settings.reasoning]

    if settings.gpu_layers is not None:
        command += ["-ngl", str(settings.gpu_layers)]
    if settings.mtp:
        command += ["--spec-type", "draft-mtp", "--spec-draft-n-max", "2"]

    return command


def runtime_check(settings: Settings | None = None) -> None:
    if not shutil.which("llama-server"):
        raise RuntimeError("llama-server missing. Install a compatible llama.cpp release and add llama-server to PATH.")

    result = subprocess.run(["llama-server", "--help"], capture_output=True, text=True, check=True, timeout=30, env=runtime_environment())
    help_text = result.stdout + result.stderr
    flags = ["--jinja", "--cache-type-k", "--cache-type-v"]
    if settings is None or settings.model == "qwen4":
        flags.extend(["--load-mode", "--lazy-mode", "--fit-target", "--cache-ram", "--reasoning"])
    if settings is not None and settings.mtp:
        flags.extend(["--spec-type", "draft-mtp", "--spec-draft-n-max"])

    for flag in flags:
        if flag not in help_text:
            raise RuntimeError(f"Runtime lacks {flag}. Update llama.cpp or use --model small for the basic runtime flags.")


def runtime_environment() -> dict[str, str]:
    return {key: value for key, value in os.environ.items() if not key.startswith("LLAMA_ARG_")}


def doctor(settings: Settings | None = None) -> None:
    print(f"Python: {sys.version.split()[0]} | Architecture: {platform.machine()}")
    print(f"Free disk: {shutil.disk_usage(ROOT).free / GIB:.1f} GiB", flush=True)
    runtime_check(settings)
    subprocess.run(["llama-server", "--version"], check=True, timeout=30, env=runtime_environment())
    if sys.platform == "darwin":
        subprocess.run(["sysctl", "hw.memsize", "vm.swapusage"], check=True, timeout=10)
        subprocess.run(["memory_pressure", "-Q"], check=True, timeout=10)
