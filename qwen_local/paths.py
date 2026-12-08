from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / ".runtime"
STATE = RUNTIME / "server.json"
LOG = RUNTIME / "server.log"
GIB = 1024**3
