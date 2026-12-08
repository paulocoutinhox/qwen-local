import json
import os
import tempfile
from pathlib import Path


def read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")

    return value


def write_json(path: Path, value: dict) -> None:
    descriptor, filename = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary_path = Path(filename)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            json.dump(value, file, indent=2)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())

        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)
