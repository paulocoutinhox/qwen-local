import hashlib
import shutil
import tomllib
from pathlib import Path

from app.hardware import hardware_info
from app.json_store import read_json
from app.paths import ROOT, RUNTIME

PROFILE_FILE = ROOT / "config" / "profiles.toml"
OPTIMIZATION_FILE = RUNTIME / "optimization.json"
PROFILE_NAMES = ("eco", "balanced", "performance", "maximum")


def read_profiles() -> dict:
    with PROFILE_FILE.open("rb") as file:
        return tomllib.load(file)


def fingerprint(quant: str) -> dict:
    binary = shutil.which("llama-server")
    if not binary:
        raise RuntimeError("llama-server missing. Install llama.cpp and add llama-server to PATH.")

    binary_path = Path(binary).resolve()
    binary_stat = binary_path.stat()
    manifest = ROOT / "models" / quant / "manifest.json"
    return {"hardware": hardware_info(), "runtime": str(binary_path), "runtime_size": binary_stat.st_size, "runtime_mtime_ns": binary_stat.st_mtime_ns, "profiles_sha256": hashlib.sha256(PROFILE_FILE.read_bytes()).hexdigest(), "model_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest()}


def optimized_profile(quant: str) -> str:
    if not OPTIMIZATION_FILE.exists():
        raise RuntimeError("No auto profile. Run uv run main.py optimize first.")

    result = read_json(OPTIMIZATION_FILE)
    if result.get("schema") != 1 or result.get("quant") != quant or result.get("fingerprint") != fingerprint(quant):
        raise RuntimeError("Auto profile is outdated. Run uv run main.py optimize again.")

    selected = result.get("selected")
    if selected not in PROFILE_NAMES:
        raise ValueError("Invalid optimized profile. Run uv run main.py optimize again.")

    return selected
