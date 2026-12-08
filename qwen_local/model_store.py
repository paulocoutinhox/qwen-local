import hashlib
import re
from pathlib import Path

from qwen_local.json_store import read_json
from qwen_local.paths import ROOT
from qwen_local.settings import Settings

REPO = "unsloth/Qwen4-35B-A3B-GGUF"
SMALL_REPO = "Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF"


def model_repo(settings: Settings) -> str:
    return REPO if settings.model == "qwen4" else SMALL_REPO


def remote_name(settings: Settings, name: str) -> str:
    return f"{settings.quant}/{name}" if settings.model == "qwen4" else name


def model_dir(settings: Settings) -> Path:
    return ROOT / "models" / settings.quant


def shard_names(settings: Settings) -> list[str]:
    if settings.model == "small":
        return ["qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"]

    return [f"Qwen4-35B-A3B-{settings.quant}-{index:05d}-of-00002.gguf" for index in (1, 2)]


def checksum(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def validate_manifest(settings: Settings, manifest: dict) -> None:
    if manifest.get("repo") != model_repo(settings) or manifest.get("quant") != settings.quant:
        raise ValueError("Model manifest does not match configuration.")

    if not isinstance(manifest.get("revision"), str) or not re.fullmatch(r"[0-9a-f]{40}", manifest["revision"]):
        raise ValueError("Invalid model revision in manifest.")

    files = manifest.get("files")
    if not isinstance(files, dict) or set(files) != set(shard_names(settings)):
        raise ValueError("Unexpected shard names in model manifest.")

    for entry in files.values():
        if not isinstance(entry, dict) or type(entry.get("size")) is not int or entry["size"] < 4 or not isinstance(entry.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError("Invalid model file metadata.")


def load_manifest(settings: Settings) -> dict:
    manifest = read_json(model_dir(settings) / "manifest.json")
    validate_manifest(settings, manifest)
    return manifest


def model_files(settings: Settings, deep: bool = False) -> list[Path]:
    directory = model_dir(settings)
    manifest = load_manifest(settings)
    paths = []
    for name in shard_names(settings):
        path = directory / name
        entry = manifest["files"][name]
        if path.stat().st_size != entry["size"]:
            raise ValueError(f"Incomplete model file: {path}")

        with path.open("rb") as file:
            if file.read(4) != b"GGUF":
                raise ValueError(f"Invalid GGUF header: {path}")

        if deep and checksum(path) != entry["sha256"]:
            raise ValueError(f"Checksum mismatch: {path}")

        paths.append(path)

    return paths
