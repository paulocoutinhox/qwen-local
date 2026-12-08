import fcntl
from collections.abc import Iterator
from contextlib import contextmanager

from qwen_local.paths import RUNTIME


@contextmanager
def project_lock(name: str) -> Iterator[None]:
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUNTIME / f"{name}.lock").open("a", encoding="utf-8") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise RuntimeError(f"Another {name} operation is active. Finish or interrupt it first.") from error

        yield
