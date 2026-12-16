"""Small runtime-file helpers: atomic writes and a single-instance lock.

- atomic_write_text / atomic_write_json: write to a temp file in the same
  directory, then os.replace() onto the target so readers never observe a
  half-written file (crash- and concurrency-safe).
- acquire_lock: non-blocking exclusive lock used by the scheduler so
  overlapping cron runs never publish twice. Standard library only:
  msvcrt.locking on Windows, fcntl.flock on POSIX (branching on os.name).
  The lock is held for the process lifetime; the OS releases it on exit.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path


def atomic_write_text(path: Path, text: str) -> None:
    """Atomically replace `path` with `text` (tmp file + os.replace)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".",
                               suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, obj) -> None:
    """Atomically replace `path` with `obj` serialized as JSON."""
    atomic_write_text(path, json.dumps(obj, ensure_ascii=False, indent=1))


def acquire_lock(lock_path: Path) -> int | None:
    """Try to take an exclusive, non-blocking single-instance lock.

    Returns the file descriptor holding the lock (keep it alive; simply
    dropping it or exiting the process releases the lock), or None if
    another process already holds it.
    """
    lock_path = Path(lock_path)
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_RDWR | os.O_CREAT, 0o666)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return None
    return fd
