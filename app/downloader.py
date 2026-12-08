import json
import shutil
import subprocess
import urllib.request

from app.json_store import write_json
from app.model_store import checksum, load_manifest, model_dir, model_files, model_repo, remote_name, shard_names, validate_manifest
from app.paths import GIB
from app.project_lock import project_lock
from app.settings import Settings


def fetch_manifest(settings: Settings) -> dict:
    repo = model_repo(settings)
    url = f"https://huggingface.co/api/models/{repo}?blobs=true"
    with urllib.request.urlopen(url, timeout=60) as response:
        metadata = json.load(response)

    siblings = {item["rfilename"]: item for item in metadata["siblings"]}
    files = {}
    for name in shard_names(settings):
        item = siblings[remote_name(settings, name)]
        files[name] = {"size": item["size"], "sha256": item["lfs"]["sha256"]}

    manifest = {"repo": repo, "quant": settings.quant, "revision": metadata["sha"], "files": files}
    validate_manifest(settings, manifest)
    return manifest


def download(settings: Settings) -> None:
    directory = model_dir(settings)
    with project_lock("download"):
        directory.mkdir(parents=True, exist_ok=True)
        manifest_path = directory / "manifest.json"
        if manifest_path.exists():
            manifest = load_manifest(settings)
            if all((directory / name).exists() for name in shard_names(settings)):
                model_files(settings)
                print(f"Model already downloaded: {directory}")
                return
        else:
            manifest = fetch_manifest(settings)
            write_json(manifest_path, manifest)

        remaining = 0
        for name, entry in manifest["files"].items():
            final = directory / name
            partial = directory / f"{name}.part"
            if final.exists():
                if final.stat().st_size != entry["size"] or checksum(final) != entry["sha256"]:
                    raise ValueError(f"Corrupt model: {final}. Remove this file and retry.")
                continue

            partial_size = partial.stat().st_size if partial.exists() else 0
            if partial_size > entry["size"]:
                raise ValueError(f"Oversized partial file: {partial}. Remove this file and retry.")

            remaining += entry["size"] - partial_size

        reserve = 10 if settings.model == "qwen4" else 2
        if remaining and shutil.disk_usage(directory).free < remaining + reserve * GIB:
            raise RuntimeError(f"Not enough disk space for download plus {reserve} GiB reserve.")

        for name, entry in manifest["files"].items():
            final = directory / name
            if final.exists():
                continue

            partial = directory / f"{name}.part"
            url = f"https://huggingface.co/{model_repo(settings)}/resolve/{manifest['revision']}/{remote_name(settings, name)}"
            if not partial.exists() or partial.stat().st_size != entry["size"]:
                command = ["curl", "--disable", "--fail", "--location", "--proto", "=https", "--proto-redir", "=https", "--retry", "3", "--connect-timeout", "30", "--speed-limit", "1024", "--speed-time", "120", "--continue-at", "-", "--output", str(partial), url]
                subprocess.run(command, check=True, timeout=86400)

            print(f"Verifying {name} ...", flush=True)
            if partial.stat().st_size != entry["size"] or checksum(partial) != entry["sha256"]:
                raise ValueError(f"Invalid download: {partial}. Remove this file and retry.")

            with partial.open("rb") as file:
                if file.read(4) != b"GGUF":
                    raise ValueError(f"Invalid GGUF header: {partial}. Remove this file and retry.")

            partial.replace(final)

        model_files(settings)
        print(f"Model ready: {directory}")
