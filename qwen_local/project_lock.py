import os
from collections.abc import Iterator
from contextlib import contextmanager

from qwen_local.paths import RUNTIME

if os.name == "nt":
    import msvcrt
else:
    import fcntl


@contextmanager
def project_lock(name: str) -> Iterator[None]:
    RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUNTIME / f"{name}.lock").open("a+b") as lock_file:
        try:
            if os.name == "nt":
                lock_file.seek(0, os.SEEK_END)
                if lock_file.tell() == 0:
                    lock_file.write(b"\0")
                    lock_file.flush()

                lock_file.seek(0)
                msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError(f"Another {name} operation is active. Finish or interrupt it first.") from error

        yield
